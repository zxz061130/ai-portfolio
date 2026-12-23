# -*- coding: utf-8 -*-
"""M3 取消令牌：把“打断”做成每轮一个可取消的 token，而不是全局状态。

每轮（turn）有自己的 CancelToken。barge-in 时只取消当前 token：
  - 触发的取消回调可以停 TTS、清播放队列、取消 LLM/ASR；
  - 旧轮次晚到的结果进 quarantine（隔离区），绝不写进新轮次；
  - 状态回到 listening，等待用户的新问题。
真正的麦克风/播放器接入时，将这里的回调替换为真实 cancel 动作即可。
"""
from __future__ import annotations

from dataclasses import dataclass, field


class Cancelled(RuntimeError):
    """当前轮次已被取消。"""


class CancelToken:
    def __init__(self, turn_id: int) -> None:
        self.turn_id = turn_id
        self._cancelled = False
        self.reason = ""
        self._callbacks: list = []

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def on_cancel(self, callback) -> None:
        if self._cancelled:
            callback(self.reason)
        else:
            self._callbacks.append(callback)

    def cancel(self, reason: str = "barge_in") -> bool:
        if self._cancelled:
            return False
        self._cancelled = True
        self.reason = reason
        for callback in list(self._callbacks):
            callback(reason)
        self._callbacks.clear()
        return True

    def check(self) -> None:
        if self._cancelled:
            raise Cancelled(f"turn {self.turn_id} cancelled: {self.reason}")


@dataclass
class Turn:
    id: int
    token: CancelToken
    state: str = "listening"
    transcript: str = ""
    reply: str = ""


@dataclass
class VoiceChain:
    state: str = "idle"
    turn_seq: int = 0
    current: Turn | None = None
    quarantine: list = field(default_factory=list)
    cancelled_actions: list = field(default_factory=list)
    events: list = field(default_factory=list)

    def new_turn(self) -> Turn:
        if self.current is not None and not self.current.token.cancelled:
            self.current.token.cancel("superseded")
        self.turn_seq += 1
        self.current = Turn(self.turn_seq, CancelToken(self.turn_seq))
        self.current.token.on_cancel(lambda reason: self.cancelled_actions.append(
            {"turn": self.turn_seq, "action": "stop_tts_and_llm", "reason": reason}
        ))
        self.state = "listening"
        self.events.append(f"new_turn:{self.turn_seq}")
        return self.current

    def mark_vad_end(self, turn: Turn) -> bool:
        if self._stale(turn, "vad_end"):
            return False
        turn.state = "transcribing"
        self.state = "transcribing"
        self.events.append(f"vad_end:{turn.id}")
        return True

    def mark_asr(self, turn: Turn, text: str) -> bool:
        if self._stale(turn, "asr"):
            return False
        turn.transcript = text
        turn.state = "thinking"
        self.state = "thinking"
        self.events.append(f"asr:{turn.id}")
        return True

    def mark_llm(self, turn: Turn, reply: str) -> bool:
        if self._stale(turn, "llm"):
            return False
        turn.reply = reply
        turn.state = "speaking"
        self.state = "speaking"
        self.events.append(f"llm:{turn.id}")
        return True

    def tts_chunk(self, turn: Turn, chunk: str) -> bool:
        if self._stale(turn, "tts"):
            return False
        self.events.append(f"tts:{turn.id}:{chunk}")
        return True

    def finish_playback(self, turn: Turn) -> bool:
        if self._stale(turn, "playback"):
            return False
        turn.state = "idle"
        self.state = "idle"
        self.events.append(f"playback_end:{turn.id}")
        return True

    def barge_in(self) -> bool:
        if self.current is None or self.current.state not in ("transcribing", "thinking", "speaking"):
            return False
        self.current.token.cancel("barge_in")
        self.current.state = "cancelled"
        self.state = "listening"
        self.events.append(f"barge_in:{self.current.id}")
        return True

    def _stale(self, turn: Turn, kind: str) -> bool:
        if self.current is not turn or turn.token.cancelled:
            self.quarantine.append({"turn": turn.id, "kind": kind})
            return True
        return False
