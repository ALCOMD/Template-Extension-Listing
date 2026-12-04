# Redraw the checked-in sample banner with an ALCOMD application icon.
param(
    [Parameter(Mandatory)] [string]$Icon,
    [string]$Destination = (Join-Path $PSScriptRoot 'banner.png')
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

function Color([string]$hex, [int]$alpha = 255) {
    [System.Drawing.Color]::FromArgb($alpha, [System.Drawing.ColorTranslator]::FromHtml($hex))
}

function Paint-Ellipse($canvas, $color, [int]$x, [int]$y, [int]$width, [int]$height) {
    $brush = [System.Drawing.SolidBrush]::new($color)
    try { $canvas.FillEllipse($brush, $x, $y, $width, $height) }
    finally { $brush.Dispose() }
}

function Paint-Card($canvas, [int]$x, [int]$y, [int]$width, [int]$height) {
    $path = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $fill = [System.Drawing.SolidBrush]::new((Color '#c8dfff' 35))
    $border = [System.Drawing.Pen]::new((Color '#c8dfff' 111), 2)
    $detail = [System.Drawing.Pen]::new((Color '#dceaff' 149), 5)
    try {
        $path.AddArc($x, $y, 28, 28, 180, 90)
        $path.AddArc(($x + $width - 28), $y, 28, 28, 270, 90)
        $path.AddArc(($x + $width - 28), ($y + $height - 28), 28, 28, 0, 90)
        $path.AddArc($x, ($y + $height - 28), 28, 28, 90, 90)
        $path.CloseFigure()
        $canvas.FillPath($fill, $path)
        $canvas.DrawPath($border, $path)
        Paint-Ellipse $canvas (Color '#a0cbff' 170) ($x + 18) ($y + 19) 25 25
        $canvas.DrawLine($detail, ($x + 57), ($y + 25), ($x + $width - 46), ($y + 25))
        $canvas.DrawLine($detail, ($x + 57), ($y + 39), ($x + $width - 82), ($y + 39))
    } finally {
        $detail.Dispose()
        $border.Dispose()
        $fill.Dispose()
        $path.Dispose()
    }
}

$bitmap = [System.Drawing.Bitmap]::new(1500, 300)
$canvas = [System.Drawing.Graphics]::FromImage($bitmap)
$iconImage = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $Icon))
$bounds = [System.Drawing.Rectangle]::new(0, 0, $bitmap.Width, $bitmap.Height)
$background = [System.Drawing.Drawing2D.LinearGradientBrush]::new(
    $bounds, (Color '#123250'), (Color '#245e95'), 5
)
try {
    $canvas.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $canvas.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $canvas.FillRectangle($background, $bounds)
    Paint-Ellipse $canvas (Color '#9bcaff' 22) -220 -290 830 830
    Paint-Ellipse $canvas (Color '#b8c6ea' 27) 990 -350 775 775
    Paint-Ellipse $canvas (Color '#7ebbfd' 47) 1055 -320 630 630
    Paint-Ellipse $canvas (Color '#9bcaff' 31) 368 -13 326 326
    Paint-Ellipse $canvas (Color '#8ebdf4' 57) 420 39 222 222
    Paint-Card $canvas 724 92 227 63
    Paint-Card $canvas 753 172 227 63
    $canvas.DrawImage($iconImage, 452, 71, 158, 158)
    $bitmap.Save($Destination, [System.Drawing.Imaging.ImageFormat]::Png)
} finally {
    $background.Dispose()
    $iconImage.Dispose()
    $canvas.Dispose()
    $bitmap.Dispose()
}
