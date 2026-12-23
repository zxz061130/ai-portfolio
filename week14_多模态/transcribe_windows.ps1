param(
    [Parameter(Mandatory=$true)][string]$AudioWav,
    [Parameter(Mandatory=$true)][string]$OutJson
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech

$engine = New-Object System.Speech.Recognition.SpeechRecognitionEngine(
    [System.Globalization.CultureInfo]::GetCultureInfo("zh-CN")
)
$engine.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$engine.SetInputToWaveFile($AudioWav)

$segments = @()
$count = 0
while ($count -lt 100) {
    try {
        $result = $engine.Recognize()
    }
    catch {
        # End of file: the recognizer raises instead of returning null.
        break
    }
    if ($null -eq $result) { break }
    $segments += [pscustomobject]@{
        text = $result.Text
        confidence = [math]::Round([double]$result.Confidence, 3)
    }
    $count += 1
}
$engine.Dispose()

$payload = [pscustomobject]@{
    engine = "Windows Speech Recognizer 8.0 (zh-CN)"
    segments = $segments
}
$json = $payload | ConvertTo-Json -Depth 5
$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($OutJson, $json, $utf8)
