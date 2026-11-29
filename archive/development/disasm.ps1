param([string]$Assembly,[string]$Type,[string]$Method)
$dir=Split-Path $Assembly
[AppDomain]::CurrentDomain.add_AssemblyResolve({param($s,$e) $p=Join-Path 'C:\Program Files\iGC.Lite' (($e.Name -split ',')[0]+'.dll'); if(Test-Path $p){[Reflection.Assembly]::LoadFrom($p)}})
$a=[Reflection.Assembly]::LoadFrom($Assembly)
$t=$a.GetType($Type)
$map=@{};[Reflection.Emit.OpCodes].GetFields() | ForEach-Object {$op=$_.GetValue($null);$map[[int]$op.Value -band 65535]=$op}
foreach($m in $t.GetMethods([Reflection.BindingFlags]'Public,NonPublic,Static,Instance') | Where-Object Name -eq $Method){
$m.ToString();$bytes=$m.GetMethodBody().GetILAsByteArray();$i=0
while($i -lt $bytes.Length){$offset=$i;$code=[int]$bytes[$i++];if($code -eq 254){$code=65280+[int]$bytes[$i++]};$op=$map[$code];$operand='';$len=0
switch($op.OperandType.ToString()){
'InlineNone'{}
'ShortInlineI'{$operand=$bytes[$i];$len=1}
'ShortInlineVar'{$operand=$bytes[$i];$len=1}
'ShortInlineBrTarget'{$operand=$bytes[$i];$len=1}
'InlineVar'{$operand=[BitConverter]::ToUInt16($bytes,$i);$len=2}
'InlineI'{$operand=[BitConverter]::ToInt32($bytes,$i);$len=4}
'InlineI8'{$operand=[BitConverter]::ToInt64($bytes,$i);$len=8}
'ShortInlineR'{$operand=[BitConverter]::ToSingle($bytes,$i);$len=4}
'InlineR'{$operand=[BitConverter]::ToDouble($bytes,$i);$len=8}
'InlineBrTarget'{$operand=[BitConverter]::ToInt32($bytes,$i);$len=4}
'InlineSwitch'{$n=[BitConverter]::ToInt32($bytes,$i);$len=4+$n*4;$operand='switch'}
default{$tok=[BitConverter]::ToInt32($bytes,$i);$len=4;try{if($op.OperandType.ToString() -eq 'InlineString'){$operand=$m.Module.ResolveString($tok)}else{$operand=$m.Module.ResolveMember($tok)}}catch{$operand=$tok}}
};$i+=$len; '{0:X4} {1} {2}' -f $offset,$op.Name,$operand
}}
