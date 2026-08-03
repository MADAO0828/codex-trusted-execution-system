[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $Arguments
)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:PYTHONPATH = Join-Path $root 'src'
& 'C:\Python312\python.exe' -m trusted_codex @Arguments
exit $LASTEXITCODE
