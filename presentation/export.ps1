# Exports the deck to PDF and the slide images used on the site.
# Requires PowerPoint. Usage: .\export.ps1
$folder = $PSScriptRoot
$pptx = Join-Path $folder 'olist-storytelling.pptx'
$pdf = Join-Path $folder 'olist-storytelling.pdf'
$images = Join-Path $folder 'slides'

$app = New-Object -ComObject PowerPoint.Application
try {
    $pres = $app.Presentations.Open($pptx, $true, $false, $false)
    $pres.SaveAs($pdf, 32)
    New-Item -ItemType Directory -Force $images | Out-Null
    Get-ChildItem $images -Filter *.png | Remove-Item
    $i = 0
    foreach ($s in $pres.Slides) {
        $i++
        $s.Export((Join-Path $images ('slide-{0:D2}.png' -f $i)), 'PNG', 1280, 720)
    }
    $pres.Close()
} finally {
    $app.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
