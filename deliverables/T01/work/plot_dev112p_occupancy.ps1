param(
    [string]$Results = 'outputs\DEV112P_offline\占座回放结果.json',
    [string]$Destination = 'outputs\DEV112P_offline\干扰测试回放.png'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms.DataVisualization, System.Drawing
$resultsData = Get-Content -LiteralPath $Results -Raw -Encoding UTF8 | ConvertFrom-Json
$chart = New-Object System.Windows.Forms.DataVisualization.Charting.Chart
$chart.Width = 1260
$chart.Height = 820
$chart.BackColor = [System.Drawing.Color]::White

$navy = [System.Drawing.Color]::FromArgb(24, 51, 82)
$blue = [System.Drawing.Color]::FromArgb(35, 93, 165)
$green = [System.Drawing.Color]::FromArgb(0, 119, 105)
$gray = [System.Drawing.Color]::FromArgb(103, 116, 129)
$grid = [System.Drawing.Color]::FromArgb(224, 229, 235)
$body = [System.Drawing.Font]::new('Segoe UI', [single]11)
$heading = [System.Drawing.Font]::new('Segoe UI', [single]13, [System.Drawing.FontStyle]::Bold)
$titleFont = [System.Drawing.Font]::new('Segoe UI', [single]21, [System.Drawing.FontStyle]::Bold)

function Add-Line($area, $name, $color, $points, $dash, $showLegend) {
    $series = $chart.Series.Add($name)
    $series.ChartArea = $area.Name
    $series.ChartType = 'Line'
    $series.Color = $color
    $series.BorderWidth = 3
    $series.BorderDashStyle = $dash
    $series.IsVisibleInLegend = $showLegend
    foreach ($point in $points) {
        [void]$series.Points.AddXY([double]$point.X, [double]$point.Y)
    }
}

$title = $chart.Titles.Add('T01 | Occupancy replay with the target seat empty')
$title.Font = $titleFont
$title.ForeColor = $navy
$title.Position = New-Object System.Windows.Forms.DataVisualization.Charting.ElementPosition 4, 2, 92, 5
$subtitle = $chart.Titles.Add('Gray band: opening baseline / warm-up. Vertical dotted lines: stopwatch events.')
$subtitle.Font = $body
$subtitle.ForeColor = $gray
$subtitle.Position = New-Object System.Windows.Forms.DataVisualization.Charting.ElementPosition 4, 7, 92, 3
$legend = $chart.Legends.Add('Methods')
$legend.Font = $body
$legend.Position = New-Object System.Windows.Forms.DataVisualization.Charting.ElementPosition 10, 11, 80, 4
$legend.LegendStyle = 'Row'
$legend.Alignment = 'Center'

$names = @(
    @{ Key = '邻座活动'; Label = 'A   Neighbor activity'; Top = 17 },
    @{ Key = '过道走动'; Label = 'B   Aisle walking'; Top = 56 }
)
foreach ($panel in $names) {
    $runName = $panel.Key
    $fixed = $resultsData.fixed_reference.replays.$runName
    $local = $resultsData.local_reference.replays.$runName
    $first = $panel.Top -eq 17
    $area = $chart.ChartAreas.Add($runName)
    $area.Position = New-Object System.Windows.Forms.DataVisualization.Charting.ElementPosition 4, $panel.Top, 92, 36
    $area.InnerPlotPosition = New-Object System.Windows.Forms.DataVisualization.Charting.ElementPosition 9, 14, 88, 64
    $area.AxisX.Minimum = 0
    $area.AxisX.Maximum = 65
    $area.AxisX.Interval = 10
    $area.AxisX.Title = 'Time from capture start (s)'
    $area.AxisY.Minimum = 0
    $area.AxisY.Maximum = 5
    $area.AxisY.Interval = 1
    $area.AxisY.Title = 'Occupancy score'
    foreach ($axis in @($area.AxisX, $area.AxisY)) {
        $axis.TitleFont = $body
        $axis.LabelStyle.Font = $body
        $axis.LabelStyle.Format = '0;0;0'
        $axis.LabelStyle.ForeColor = $navy
        $axis.TitleForeColor = $navy
        $axis.LineColor = $gray
        $axis.MajorGrid.LineColor = $grid
        $axis.MajorTickMark.LineColor = $gray
    }
    $section = $chart.Titles.Add($panel.Label)
    $section.Font = $heading
    $section.ForeColor = $navy
    $section.Alignment = 'MiddleLeft'
    $section.Position = New-Object System.Windows.Forms.DataVisualization.Charting.ElementPosition 13, $panel.Top, 80, 4

    $warmup = New-Object System.Windows.Forms.DataVisualization.Charting.StripLine
    $warmup.IntervalOffset = 0
    $warmup.StripWidth = $local.evaluation_start_s
    $warmup.BackColor = [System.Drawing.Color]::FromArgb(237, 240, 244)
    $area.AxisX.StripLines.Add($warmup)
    foreach ($event in $fixed.events_s.PSObject.Properties) {
        $marker = New-Object System.Windows.Forms.DataVisualization.Charting.StripLine
        $marker.IntervalOffset = $event.Value
        $marker.BorderColor = $gray
        $marker.BorderWidth = 1
        $marker.BorderDashStyle = 'Dot'
        $area.AxisX.StripLines.Add($marker)
    }
    $fixedPoints = foreach ($window in $fixed.window_scores) {
        @{ X = ($window.start_s + $window.end_s) / 2; Y = $window.score }
    }
    $localPoints = foreach ($window in $local.window_scores) {
        if ($window.start_s -ge $local.evaluation_start_s) {
            @{ X = ($window.start_s + $window.end_s) / 2; Y = $window.score }
        }
    }
    $fixedLimit = @(@{ X = 0; Y = $fixed.threshold }, @{ X = $fixed.end_s; Y = $fixed.threshold })
    $localLimit = @(@{ X = $local.evaluation_start_s; Y = $local.threshold }, @{ X = $local.end_s; Y = $local.threshold })
    $suffix = if ($first) { '' } else { ' (aisle)' }
    Add-Line $area ('Fixed score' + $suffix) $blue $fixedPoints 'Solid' $first
    Add-Line $area ('Fixed threshold' + $suffix) $blue $fixedLimit 'Dash' $first
    Add-Line $area ('Per-run score' + $suffix) $green $localPoints 'Solid' $first
    Add-Line $area ('Per-run threshold' + $suffix) $green $localLimit 'Dash' $first
}

try {
    $path = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
    $chart.SaveImage($path, 'Png')
} finally {
    $chart.Dispose()
}
