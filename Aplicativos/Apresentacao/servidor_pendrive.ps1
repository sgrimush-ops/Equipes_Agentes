param(
  [string]$RootDir = $PSScriptRoot
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$htmlFile = Join-Path $RootDir 'gestao_inteligencia_comercial.html'
$mdFile   = Join-Path $RootDir 'gestao_dados.md'
$jsonFile = Join-Path $RootDir 'gestao_dados.json'

if (-not (Test-Path $htmlFile)) {
  Write-Host "Erro: arquivo gestao_inteligencia_comercial.html nao encontrado em $RootDir" -ForegroundColor Red
  exit 1
}

$listener = $null
$port = 8765
for ($p = 8765; $p -le 8785; $p++) {
  try {
    $l = New-Object System.Net.HttpListener
    $l.Prefixes.Add("http://localhost:$p/")
    $l.Start()
    $listener = $l
    $port = $p
    break
  } catch {
    if ($l) { $l.Close() }
  }
}

if (-not $listener) {
  Write-Host "Erro: nao foi possivel abrir nenhuma porta local entre 8765 e 8785." -ForegroundColor Red
  exit 1
}

$url = "http://localhost:$port/"
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " Gestao de Inteligencia Comercial - Modo Pendrive Ativo" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " Pasta: $RootDir"
Write-Host " Endereco: $url" -ForegroundColor Green
Write-Host " Os arquivos .html, .json e .md serao salvos nesta pasta."
Write-Host " Mantenha esta janela aberta enquanto estiver editando."
Write-Host ""

Start-Process $url

function Send-Response($ctx, [int]$statusCode, [string]$contentType, [byte[]]$bytes) {
  $res = $ctx.Response
  $res.StatusCode = $statusCode
  $res.ContentType = $contentType
  $res.Headers.Add('Cache-Control', 'no-store, no-cache, must-revalidate')
  $res.ContentLength64 = $bytes.Length
  $res.OutputStream.Write($bytes, 0, $bytes.Length)
  $res.OutputStream.Close()
}

try {
  while ($listener.IsListening) {
    $ctx = $listener.GetContext()
    $req = $ctx.Request
    $path = $req.Url.AbsolutePath

    try {
      if ($req.HttpMethod -eq 'GET' -and ($path -eq '/' -or $path -eq '/gestao_inteligencia_comercial.html')) {
        $bytes = [System.IO.File]::ReadAllBytes($htmlFile)
        Send-Response $ctx 200 'text/html; charset=utf-8' $bytes
        continue
      }

      if ($req.HttpMethod -eq 'GET' -and $path -eq '/status') {
        $json = '{"ok":true,"mode":"pendrive-server"}'
        Send-Response $ctx 200 'application/json; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes($json))
        continue
      }

      if ($req.HttpMethod -eq 'POST' -and $path -eq '/salvar') {
        $reader = New-Object System.IO.StreamReader($req.InputStream, [System.Text.Encoding]::UTF8)
        $body = $reader.ReadToEnd()
        $reader.Close()

        $payload = $body | ConvertFrom-Json
        $docText = [string]$payload.doc
        $editCount = if ($null -ne $payload.editCount) { [int]$payload.editCount } else { 0 }
        $savedAt = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')

        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($mdFile, $docText, $utf8NoBom)

        $backupObj = [ordered]@{
          updatedAt = $savedAt
          editCount = $editCount
          doc       = $docText
        }
        $backupJson = $backupObj | ConvertTo-Json -Depth 4
        [System.IO.File]::WriteAllText($jsonFile, $backupJson, $utf8NoBom)

        $htmlContent = [System.IO.File]::ReadAllText($htmlFile, $utf8NoBom)
        $jsString = ($docText | ConvertTo-Json -Compress)
        $newBlock = "/* __DEFAULT_MD_START__ */`r`n  const DEFAULT_MD = $jsString;`r`n  /* __DEFAULT_MD_END__ */"
        $pattern = '/\*\s*__DEFAULT_MD_START__\s*\*/[\s\S]*?/\*\s*__DEFAULT_MD_END__\s*\*/'
        if ($htmlContent -match $pattern) {
          $updatedHtml = [regex]::Replace($htmlContent, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $newBlock }, 1)
          [System.IO.File]::WriteAllText($htmlFile, $updatedHtml, $utf8NoBom)
        }

        Write-Host "[$savedAt] Alteracoes salvas em HTML, JSON e MD." -ForegroundColor Green
        $okJson = (@{ ok = $true; savedAt = $savedAt } | ConvertTo-Json -Compress)
        Send-Response $ctx 200 'application/json; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes($okJson))
        continue
      }

      Send-Response $ctx 404 'text/plain; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes('Not Found'))
    } catch {
      $errMsg = $_.Exception.Message
      Write-Host "Erro ao processar requisicao: $errMsg" -ForegroundColor Red
      $errJson = (@{ ok = $false; error = $errMsg } | ConvertTo-Json -Compress)
      Send-Response $ctx 500 'application/json; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes($errJson))
    }
  }
} finally {
  if ($listener) { $listener.Stop(); $listener.Close() }
}
