# Relais local : si GitHub n'a pas lancé le moteur depuis plus de 14 h, on le lance.
# (GitHub lance le moteur environ 2 fois par jour, parfois avec beaucoup de retard.)
param([double]$Seuil = 14, [switch]$Essai)
$repo = "idiasila2015-web/internet-archaeologist"
$gh   = "C:\Program Files\GitHub CLI\gh.exe"
$log  = Join-Path $PSScriptRoot "relance.log"
# La connexion GitHub a été faite depuis l'app Claude (MSIX) : sa configuration gh est dans ce dossier.
$cfg  = "$env:LOCALAPPDATA\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\GitHub CLI"
if (Test-Path "$cfg\hosts.yml") { $env:GH_CONFIG_DIR = $cfg }
function Ecrire($t) { [IO.File]::AppendAllText($log, "$(Get-Date -f s) $t`r`n", [Text.Encoding]::UTF8) }
try {
  $sortie = & $gh run list -R $repo -w "Moteur autonome" -L 1 --json createdAt --jq ".[0].createdAt" 2>&1 | Out-String
  $sortie = $sortie.Trim()
  $date = [datetime]::MinValue
  if (-not [datetime]::TryParse($sortie, [Globalization.CultureInfo]::InvariantCulture,
        [Globalization.DateTimeStyles]::AdjustToUniversal, [ref]$date)) {
    Ecrire "impossible de lire la dernière exécution : $sortie"
    exit 1
  }
  $age = ((Get-Date).ToUniversalTime() - $date).TotalHours
  if ($Essai) { Ecrire "essai : dernière exécution il y a $([math]::Round($age,1)) h (seuil $Seuil h)"; exit 0 }
  if ($age -gt $Seuil) {
    $r = & $gh workflow run engine.yml -R $repo 2>&1 | Out-String
    Ecrire "relancé (dernière exécution il y a $([math]::Round($age,1)) h) $($r.Trim())"
  }
} catch { Ecrire "erreur : $_" }
