# Usa o pacote como uma pessoa usaria, sem o Python nem o Node da maquina. Roda no GitHub Actions.
$ErrorActionPreference = 'Stop'
$zip = (Get-ChildItem dist/*-windows.zip).FullName
$instalador = (Get-ChildItem dist/*-instalador.exe).FullName
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
$dados = "$env:LOCALAPPDATA\DnD Master Assistant"
$endereco = 'http://127.0.0.1:8765'

function Parar {
  Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
  Start-Sleep 2
}

function Usar($pasta, $esperado) {
  Start-Process "$pasta\iniciar.bat" -ArgumentList '--sem-navegador' -WindowStyle Hidden
  foreach ($tentativa in 1..60) {
    Start-Sleep 1
    if (Test-Connection 127.0.0.1 -TcpPort 8765) { break }
  }
  $situacao = Invoke-RestMethod "$endereco/api/situacao"
  if ($situacao.pasta_dados -ne $esperado) { throw "Dados em $($situacao.pasta_dados), e não em $esperado" }
  $pagina = Invoke-WebRequest "$endereco/regras"
  if ($pagina.Content -notmatch '<div id="root">') { throw 'A interface não abriu.' }
  $processo = (Get-NetTCPConnection -LocalPort 8765 -State Listen | Select-Object -First 1).OwningProcess
  $programa = (Get-Process -Id $processo).Path
  if ($programa -ne "$pasta\runtime\python.exe") { throw "Rodou com $programa" }
  # O PyMuPDF tem de achar a biblioteca da Microsoft que vai no pacote.
  $origem = & "$pasta\runtime\python.exe" -c "import ctypes as c, os, sys, pymupdf; n = c.create_unicode_buffer(999); k = c.WinDLL('kernel32'); k.GetModuleHandleW.restype = c.c_void_p; k.GetModuleFileNameW(c.c_void_p(k.GetModuleHandleW('msvcp140.dll')), n, 999); print('do pacote' if os.path.dirname(n.value).lower() == sys.prefix.lower() else ascii(n.value))"
  if ($origem -ne 'do pacote') { throw "msvcp140.dll veio de $origem" }
}

Write-Output '1. Pasta compactada, em um caminho com espaço e acento'
$pasta = "$env:RUNNER_TEMP\Mesa de João"
Expand-Archive $zip $pasta
$solto = "$pasta\DnD Master Assistant"
Usar $solto $dados
$saida = cmd /c "`"$solto\importar_livros.bat`" < nul" | Out-String
if ($saida -notmatch 'Nenhum PDF encontrado') { throw $saida }
Push-Location "$solto\backend"
& "$solto\runtime\python.exe" "$PSScriptRoot\testar_importacao.py" "$env:RUNNER_TEMP\Livros de João"
if ($LASTEXITCODE) { throw 'A importação dos livros falhou.' }
Pop-Location
Invoke-RestMethod "$endereco/api/campanhas" -Method Post -ContentType 'application/json' -Body '{"nome":"Fica"}' | Out-Null
Parar

Write-Output '2. Uma pasta data ao lado tem preferência'
New-Item -ItemType Directory "$solto\data" | Out-Null
Usar $solto "$solto\data"
Parar

Write-Output '3. Instalador, por cima de si mesmo'
$destino = "$env:LOCALAPPDATA\Programs\DnD Master Assistant"
foreach ($vez in 1..2) {
  $feito = Start-Process $instalador -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/TASKS=mesa' -Wait -PassThru
  if ($feito.ExitCode) { throw "O instalador terminou com $($feito.ExitCode)" }
}
$atalho = Join-Path ([Environment]::GetFolderPath('Desktop')) 'D&D Master Assistant.lnk'
if (-not (Test-Path $atalho)) { throw 'Faltou o atalho na área de trabalho.' }
Usar $destino $dados
$campanhas = Invoke-RestMethod "$endereco/api/campanhas"
if ($campanhas.nome -notcontains 'Fica') { throw 'A campanha não continuou depois de instalar.' }
Parar

Write-Output '4. Desinstalar guarda os dados'
Start-Process "$destino\unins000.exe" -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES' -Wait
Start-Sleep 5
if (Test-Path "$destino\runtime") { throw 'Sobrou o programa depois de desinstalar.' }
if (-not (Test-Path "$dados\database\campanhas.db")) { throw 'Os dados sumiram.' }
Write-Output 'Tudo certo.'
