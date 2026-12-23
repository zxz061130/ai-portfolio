import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from m3_cancel import Cancelled, CancelToken, VoiceChain


class CancelTokenTest(unittest.TestCase):
    def test_cancel_token_calls_callbacks_and_raises_on_check(self):
        token = CancelToken(1)
        called = []
        token.on_cancel(lambda reason: called.append(reason))
        self.assertTrue(token.cancel("barge_in"))
        self.assertTrue(token.cancelled)
        self.assertEqual(called, ["barge_in"])
        with self.assertRaises(Cancelled):
            token.check()

    def test_barge_in_while_speaking_cancels_and_quarantines_late_tts(self):
        chain = VoiceChain()
        turn = chain.new_turn()
        self.assertTrue(chain.mark_asr(turn, "请帮我读课文"))
        self.assertTrue(chain.mark_llm(turn, "好，请从第一段开始。"))
        self.assertEqual(chain.state, "speaking")
        self.assertTrue(chain.tts_chunk(turn, "chunk-1"))
        self.assertTrue(chain.barge_in())
        self.assertEqual(chain.state, "listening")
        self.assertEqual(turn.state, "cancelled")
        self.assertFalse(chain.tts_chunk(turn, "late-chunk"))
        self.assertFalse(chain.finish_playback(turn))
        self.assertEqual(chain.quarantine, [
            {"turn": 1, "kind": "tts"},
            {"turn": 1, "kind": "playback"},
        ])
        self.assertTrue(chain.cancelled_actions)

    def test_barge_in_while_thinking_stops_llm_result(self):
        chain = VoiceChain()
        turn = chain.new_turn()
        chain.mark_vad_end(turn)
        chain.mark_asr(turn, "再说一遍")
        self.assertTrue(chain.barge_in())
        self.assertFalse(chain.mark_llm(turn, "旧回答"))
        self.assertFalse(chain.tts_chunk(turn, "旧音频"))
        self.assertNotEqual(chain.state, "speaking")
        self.assertEqual(chain.quarantine, [{"turn": 1, "kind": "llm"}, {"turn": 1, "kind": "tts"}])

    def test_new_turn_uses_new_token_and_old_result_goes_to_quarantine(self):
        chain = VoiceChain()
        old = chain.new_turn()
        new = chain.new_turn()
        self.assertNotEqual(old.token, new.token)
        self.assertNotEqual(old.id, new.id)
        self.assertTrue(old.token.cancelled)
        self.assertFalse(chain.mark_llm(old, "旧轮次回答"))
        self.assertEqual(chain.quarantine[-1], {"turn": old.id, "kind": "llm"})

    def test_normal_turn_finishes_to_idle(self):
        chain = VoiceChain()
        turn = chain.new_turn()
        chain.mark_vad_end(turn)
        chain.mark_asr(turn, "你好")
        chain.mark_llm(turn, "你好，请继续。")
        self.assertTrue(chain.finish_playback(turn))
        self.assertEqual(chain.state, "idle")


if __name__ == "__main__":
    unittest.main()
