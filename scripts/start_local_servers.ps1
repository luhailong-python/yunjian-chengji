# 一键同时拉起《云间城记》局外平台城建服 (:18080) 与独立实时多人战斗服 (:18081)
# 使用仓库相对路径，换电脑 clone --recurse-submodules 后即可直接运行。
$Root = Split-Path -Parent $PSScriptRoot
$CityDir = Join-Path $Root "server\go\city_node"
$BattleDir = Join-Path $Root "battle"

Write-Host "[yunjian] Starting platform city_node (:18080) from $CityDir ..."
Start-Process -FilePath "pwsh" -WorkingDirectory $CityDir -ArgumentList "-NoExit","-Command","go run . -f etc/city_node.json"

Write-Host "[yunjian] Starting standalone battle node (:18081) from $BattleDir ..."
Start-Process -FilePath "pwsh" -WorkingDirectory $BattleDir -ArgumentList "-NoExit","-Command","go run . -f etc/defense_node.json"

Write-Host "[yunjian] Both servers launched: city_node=http://127.0.0.1:18080  battle=http://127.0.0.1:18081"
