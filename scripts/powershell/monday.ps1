param([Parameter(ValueFromRemainingArguments=$true)][string[]]$ArgsList)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
python "$root\modules\monday_cmd.py" @ArgsList