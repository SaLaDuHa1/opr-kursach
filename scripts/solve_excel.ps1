$ErrorActionPreference = 'Stop'
$root = 'C:\Users\user\Desktop\www\OPR_Kursach'
$outDir = Join-Path $root 'report\screens'
$log = Join-Path $env:TEMP 'solve_excel_log.txt'
function W($m) { Add-Content -Path $log -Value $m -Encoding UTF8 }
Set-Content -Path $log -Value 'start' -Encoding UTF8

$xlsx = Join-Path $root 'report\excel\OPR_Excel_solution.xlsx'
if (-not (Test-Path $xlsx)) { throw "Workbook not found: $xlsx" }

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false

try {
    $null = $excel.Workbooks.Open('C:\Program Files\Microsoft Office\root\Office16\Library\SOLVER\SOLVER.XLAM')
    $wb = $excel.Workbooks.Open($xlsx)
    W ("opened sheets: " + ((@($wb.Worksheets | ForEach-Object { $_.Name })) -join ' | '))

    # ---- export model sheet (before solving) ----
    $model = $wb.Worksheets.Item('Model')
    $model.Activate()
    $excel.CalculateFull()
    $pdfModel = Join-Path $outDir 'excel_model.pdf'
    $model.ExportAsFixedFormat(0, $pdfModel)
    W ("model exported: " + (Test-Path $pdfModel))

    # ---- run Solver ----
    $null = $excel.Run('SolverReset')
    $null = $excel.Run('SolverOk', '$C$17', 1, 0, '$C$13:$E$13', 2, 'Simplex LP')
    $null = $excel.Run('SolverAdd', '$C$18', 1, '$C$9')
    $null = $excel.Run('SolverAdd', '$C$13', 3, '$C$8')
    $null = $excel.Run('SolverAdd', '$D$13', 3, '$D$8')
    $null = $excel.Run('SolverAdd', '$E$13', 3, '$E$8')
    $solveResult = $excel.Run('SolverSolve', $true)
    W ("solve result=" + $solveResult)
    try {
        $arr = [object[]]@(1, 2)
        $null = $excel.Run('SolverFinish', 1, $arr)
        W 'solver reports requested'
    } catch {
        W ("reports request err: " + $_.Exception.Message)
        $null = $excel.Run('SolverFinish', 1)
    }
    $excel.CalculateFull()
    W ("after solve x=" + $model.Range('C13').Value2 + ',' + $model.Range('D13').Value2 + ',' + $model.Range('E13').Value2 + ' F=' + $model.Range('C17').Value2 + ' mat=' + $model.Range('C18').Value2)

    # ---- export result sheet (after solving) ----
    $res = $wb.Worksheets.Item('Result')
    $res.Activate()
    $excel.CalculateFull()
    $pdfResult = Join-Path $outDir 'excel_result.pdf'
    $res.ExportAsFixedFormat(0, $pdfResult)
    W ("result exported: " + (Test-Path $pdfResult))

    # ---- Solver reports -> sensitivity ----
    try {
        $names = @($wb.Worksheets | ForEach-Object { $_.Name })
        W ("sheets after reports: " + ($names -join ' | '))
        $sens = $null
        foreach ($n in $names) {
            if ($n -match 'устойчив' -or $n -match 'Sensitivity') { $sens = $wb.Worksheets.Item($n) }
        }
        if ($sens -ne $null) {
            $sens.Activate()
            $sens.PageSetup.Orientation = 1
            $sens.PageSetup.Zoom = $false
            $sens.PageSetup.FitToPagesWide = 1
            $sens.PageSetup.FitToPagesTall = 1
            $sens.PageSetup.LeftMargin = 28
            $sens.PageSetup.RightMargin = 28
            $sens.PageSetup.TopMargin = 28
            $sens.PageSetup.BottomMargin = 28
            $sens.PageSetup.PrintArea = $sens.UsedRange.Address()
            $pdfSens = Join-Path $outDir 'excel_sensitivity.pdf'
            $sens.ExportAsFixedFormat(0, $pdfSens)
            W ("sensitivity exported: " + (Test-Path $pdfSens) + " area=" + $sens.UsedRange.Address())
        } else {
            W 'sensitivity sheet not found'
        }
    } catch {
        W ("reports err: " + $_.Exception.Message)
    }

    # ---- save workbook with the solved values ----
    $wb.Save()
    W 'workbook saved'
    $wb.Close($false)
} catch {
    W ("FATAL: " + $_.Exception.Message)
    throw
} finally {
    try { $excel.Quit() } catch {}
    try { [System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null } catch {}
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
    W 'done'
}
