# Exporta a apresentação para PDF e as imagens dos slides usadas no site.
# Precisa do PowerPoint instalado. Uso: .\exportar.ps1
$pasta = $PSScriptRoot
$pptx = Join-Path $pasta 'olist-storytelling.pptx'
$pdf = Join-Path $pasta 'olist-storytelling.pdf'
$imagens = Join-Path $pasta 'slides'

$app = New-Object -ComObject PowerPoint.Application
try {
    $pres = $app.Presentations.Open($pptx, $true, $false, $false)
    $pres.SaveAs($pdf, 32)
    New-Item -ItemType Directory -Force $imagens | Out-Null
    Get-ChildItem $imagens -Filter *.png | Remove-Item
    $i = 0
    foreach ($s in $pres.Slides) {
        $i++
        $s.Export((Join-Path $imagens ('slide-{0:D2}.png' -f $i)), 'PNG', 1280, 720)
    }
    $pres.Close()
} finally {
    $app.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
