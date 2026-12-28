<#
.SYNOPSIS
    Automatiza o ambiente local de desenvolvimento da Janine Cosméticos.

.EXAMPLE
    .\dev.ps1              # Sobe banco, aplica migrações, inicia API e site (Ctrl+C encerra API/site)
    .\dev.ps1 -Setup       # Configuração inicial completa (venv, deps, banco, seed e admin)
    .\dev.ps1 -Janelas     # Abre API e site em janelas separadas (útil para ver links de e-mail)
    .\dev.ps1 -Abrir       # Abre http://localhost:3000 automaticamente
    .\dev.ps1 -Status      # Mostra status do PostgreSQL e das portas 8000/3000
    .\dev.ps1 -Parar       # Para o PostgreSQL local de desenvolvimento
#>
[CmdletBinding(DefaultParameterSetName = "Run")]
param(
    [Parameter(ParameterSetName = "Setup")]
    [switch]$Setup,

    [Parameter(ParameterSetName = "Run")]
    [Parameter(ParameterSetName = "Setup")]
    [switch]$Janelas,

    [Parameter(ParameterSetName = "Run")]
    [Parameter(ParameterSetName = "Setup")]
    [switch]$Abrir,

    [Parameter(ParameterSetName = "Status")]
    [switch]$Status,

    [Parameter(ParameterSetName = "Parar")]
    [switch]$Parar
)

$ErrorActionPreference = "Stop"

$Raiz = $PSScriptRoot
$Backend = Join-Path $Raiz "backend"
$Frontend = Join-Path $Raiz "frontend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
$NodeModules = Join-Path $Frontend "node_modules"

function Escrever-Passo([string]$Texto) {
    Write-Host "`n==> $Texto" -ForegroundColor Cyan
}

function Testa-Porta([int]$Porta) {
    $cliente = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $cliente.BeginConnect("127.0.0.1", $Porta, $null, $null)
        if ($async.AsyncWaitHandle.WaitOne(200, $false) -and $cliente.Connected) {
            $cliente.EndConnect($async)
            return $true
        }
        return $false
    } catch {
        return $false
    } finally {
        $cliente.Dispose()
    }
}

function Executar-NoBackend([string[]]$Argumentos, [switch]$AceitarErro) {
    Push-Location $Backend
    try {
        & $Python @Argumentos
        if (-not $AceitarErro -and $LASTEXITCODE -ne 0) {
            throw "Comando falhou no backend (código $LASTEXITCODE): $($Argumentos -join ' ')"
        }
    } finally {
        Pop-Location
    }
}

function Parar-Arvore([System.Diagnostics.Process]$Processo) {
    if ($null -eq $Processo) { return }
    try {
        if (-not $Processo.HasExited) {
            & taskkill /PID $Processo.Id /T /F 2>$null | Out-Null
        }
    } catch {
        # Processo já encerrado.
    }
}

if ($Status) {
    Write-Host "PostgreSQL (55432): " -NoNewline
    if (Test-Path $Python) {
        Executar-NoBackend @("scripts/dev_db.py", "status") -AceitarErro
    } else {
        Write-Host "venv não criada" -ForegroundColor Yellow
    }
    $apiAtiva = if (Testa-Porta 8000) { "rodando" } else { "parado" }
    $siteAtivo = if (Testa-Porta 3000) { "rodando" } else { "parado" }
    Write-Host "API (8000):         $apiAtiva"
    Write-Host "Site (3000):        $siteAtivo"
    return
}

if ($Parar) {
    if (-not (Test-Path $Python)) {
        Write-Host "Ambiente backend não encontrado." -ForegroundColor Yellow
        return
    }
    Escrever-Passo "Parando PostgreSQL local"
    Executar-NoBackend @("scripts/dev_db.py", "stop") -AceitarErro
    return
}

# 1. Dependências (primeira vez ou -Setup)
if ($Setup -or -not (Test-Path $Python)) {
    if (-not (Test-Path $Python)) {
        Escrever-Passo "Criando virtualenv do backend"
        Push-Location $Backend
        try {
            & python -m venv .venv
            if ($LASTEXITCODE -ne 0) { throw "Falha ao criar .venv. Confira se o Python está no PATH." }
        } finally {
            Pop-Location
        }
    }
    Escrever-Passo "Instalando dependências do backend"
    Executar-NoBackend @("-m", "pip", "install", "-r", "requirements-dev.txt")
}

if ($Setup -or -not (Test-Path $NodeModules)) {
    Escrever-Passo "Instalando dependências do frontend (npm ci)"
    Push-Location $Frontend
    try {
        & npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw "Falha ao executar npm ci." }
    } finally {
        Pop-Location
    }
}

# 2. Banco e migrações
Escrever-Passo "Iniciando PostgreSQL local"
Executar-NoBackend @("scripts/dev_db.py", "start")

Escrever-Passo "Aplicando migrações (alembic upgrade head)"
Executar-NoBackend @("-m", "alembic", "upgrade", "head")

if ($Setup) {
    Escrever-Passo "Populando catálogo de exemplo (se o banco estiver vazio)"
    Executar-NoBackend @("-m", "app.seed") -AceitarErro

    $resposta = Read-Host "`nDeseja criar/atualizar o usuário administrador agora? (s/N)"
    if ($resposta -match "^[sS]") {
        $nome = Read-Host "Nome"
        $email = Read-Host "E-mail"
        Executar-NoBackend @("-m", "app.cli", "criar-admin", "--nome", $nome, "--email", $email)
    }
}

# 3. Checa portas antes de subir
if (Testa-Porta 8000) {
    throw "A porta 8000 já está em uso. Feche a API atual antes de rodar .\dev.ps1."
}
if (Testa-Porta 3000) {
    throw "A porta 3000 já está em uso. Feche o Next.js atual antes de rodar .\dev.ps1."
}

$env:PYTHONUTF8 = "1"

# 4. Sobe API e Site
Escrever-Passo "Subindo API e Site"
Write-Host "  Loja:   http://localhost:3000" -ForegroundColor Green
Write-Host "  Painel: http://localhost:3000/admin" -ForegroundColor Green
Write-Host "  API:    http://127.0.0.1:8000/api/docs" -ForegroundColor Green

if ($Janelas) {
    Start-Process -FilePath "powershell" -WorkingDirectory $Backend -ArgumentList @(
        "-NoExit", "-Command",
        "`$env:PYTHONUTF8='1'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000 --reload"
    ) | Out-Null

    Start-Process -FilePath "powershell" -WorkingDirectory $Frontend -ArgumentList @(
        "-NoExit", "-Command",
        "npm.cmd run dev"
    ) | Out-Null

    if ($Abrir) {
        Start-Sleep -Seconds 3
        Start-Process "http://localhost:3000" | Out-Null
    }
    Write-Host "`nServidores abertos em janelas separadas. O PostgreSQL segue ativo (use .\dev.ps1 -Parar quando quiser pará-lo)." -ForegroundColor DarkGray
    return
}

$api = $null
$site = $null
try {
    $api = Start-Process -FilePath $Python `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--port", "8000", "--reload") `
        -WorkingDirectory $Backend -NoNewWindow -PassThru

    $site = Start-Process -FilePath "npm.cmd" `
        -ArgumentList @("run", "dev") `
        -WorkingDirectory $Frontend -NoNewWindow -PassThru

    if ($Abrir) {
        $tentativas = 0
        while ($tentativas -lt 30 -and -not (Testa-Porta 3000)) {
            Start-Sleep -Milliseconds 500
            $tentativas++
        }
        if (Testa-Porta 3000) {
            Start-Process "http://localhost:3000" | Out-Null
        }
    }

    Write-Host "`nPressione Ctrl+C para encerrar API e Site (o PostgreSQL continua rodando).`n" -ForegroundColor DarkGray
    while (-not $api.HasExited -and -not $site.HasExited) {
        Start-Sleep -Milliseconds 500
    }
    if ($api.HasExited) {
        Write-Host "`nA API encerrou (código $($api.ExitCode))." -ForegroundColor Yellow
    }
    if ($site.HasExited) {
        Write-Host "`nO site encerrou (código $($site.ExitCode))." -ForegroundColor Yellow
    }
} finally {
    Parar-Arvore $api
    Parar-Arvore $site
    Write-Host "`nAPI e Site encerrados. Para parar o banco: .\dev.ps1 -Parar" -ForegroundColor DarkGray
}
