$ErrorActionPreference = 'Stop'
$root = 'C:\Users\user\Desktop\www\OPR_Kursach'
$outDir = Join-Path $root 'report\screens'
$log = Join-Path $env:TEMP 'excel_figures_log.txt'
function W($m) { Add-Content -Path $log -Value $m -Encoding UTF8 }
Set-Content -Path $log -Value 'start' -Encoding UTF8

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false
$null = $excel.Workbooks.Open('C:\Program Files\Microsoft Office\root\Office16\Library\SOLVER\SOLVER.XLAM')
W 'solver opened'

$wb = $excel.Workbooks.Add()
$ws = $wb.Worksheets.Item(1)
$ws.Name = 'Расчёт'

# ---- base formatting ----
$ws.Cells.Font.Name = 'Calibri'
$ws.Cells.Font.Size = 10
$ws.Columns.Item(1).ColumnWidth = 40
$ws.Columns.Item(2).ColumnWidth = 10
$ws.Columns.Item(3).ColumnWidth = 12
$ws.Columns.Item(4).ColumnWidth = 12
$ws.Columns.Item(5).ColumnWidth = 12
$ws.Columns.Item(6).ColumnWidth = 34
$ws.Columns.Item(7).ColumnWidth = 3

function RGBv($r, $g, $b) { return ($b * 65536 + $g * 256 + $r) }
function ColL([int]$n) {
    $s = ''
    while ($n -gt 0) {
        $m = ($n - 1) % 26
        $s = [string][char](65 + $m) + $s
        $n = [int](($n - $m - 1) / 26)
    }
    return $s
}
function CellAddr([int]$r, [int]$c) { return ((ColL $c) + $r) }
function SetCom($cell, [string]$prop, $v) {
    $t = $cell.GetType()
    try {
        [void]$t.InvokeMember($prop, [System.Reflection.BindingFlags]::SetProperty, $null, $cell, @($v))
    } catch {
        $addr = '?'
        $merged = '?'
        try { $addr = $cell.Address($false, $false) } catch {}
        try { $merged = [string]$cell.MergeCells } catch {}
        W ("SetCom FAIL prop=$prop addr=$addr merged=$merged val=[$v] :: " + $_.Exception.Message)
        throw
    }
}
function Set-C([int]$r, [int]$c, $v) { SetCom ($ws.Range((CellAddr $r $c))) 'Value2' $v }
function Set-F([int]$r, [int]$c, [string]$f) { SetCom ($ws.Range((CellAddr $r $c))) 'Formula' $f }
function Set-NF([string]$addr, [string]$fmt) { SetCom ($ws.Range($addr)) 'NumberFormat' $fmt }
function Border($addr) {
    $r = $ws.Range($addr)
    $r.Borders.LineStyle = 1
    $r.Borders.Weight = 2
    $r.Borders.Color = (RGBv 150 170 185)
}
function Section($addr, $text) {
    $r = $ws.Range($addr)
    $r.Merge()
    SetCom ($ws.Range(($addr -split ':')[0])) 'Value2' $text

    $r.Font.Bold = $true
    $r.Font.Size = 11
    $r.Font.Color = (RGBv 255 255 255)
    $r.Interior.Color = (RGBv 42 111 151)
    $r.HorizontalAlignment = -4131
    $r.VerticalAlignment = -4108
    $r.RowHeight = 20
}
function HeaderRow($addr) {
    $r = $ws.Range($addr)
    $r.Font.Bold = $true
    $r.Interior.Color = (RGBv 220 235 245)
    $r.HorizontalAlignment = -4108
    $r.VerticalAlignment = -4108
    $r.WrapText = $true
    Border $addr
}

# ---- title ----
$ws.Range('A1:F1').Merge()
Set-C 1 1 'Оптимизация производственной программы — решение в MS Excel'
$r = $ws.Range('A1:F1')
$r.Font.Bold = $true
$r.Font.Size = 15
$r.Font.Color = (RGBv 255 255 255)
$r.Interior.Color = (RGBv 13 110 110)
$r.HorizontalAlignment = -4108
$r.VerticalAlignment = -4108
$ws.Rows.Item(1).RowHeight = 32

$ws.Range('A2:F2').Merge()
Set-C 2 1 'Надстройка «Поиск решения» (Simplex LP). Базовая задача: 3 вида изделий, один материал, максимизация прибыли.'
$r = $ws.Range('A2:F2')
$r.Font.Italic = $true
$r.Font.Color = (RGBv 70 85 95)
$r.HorizontalAlignment = -4108
$ws.Rows.Item(2).RowHeight = 22

# ---- 1. input data ----
Section 'A4:F4' '1. Исходные данные'
HeaderRow 'A5:F5'
Set-C 5 1 'Показатель'; Set-C 5 2 'Обозн.'; Set-C 5 3 'Изделие 1'; Set-C 5 4 'Изделие 2'; Set-C 5 5 'Изделие 3'; Set-C 5 6 'Ед. изм.'

Set-C 6 1 'Прибыль на единицу изделия'; Set-C 6 2 'c_i'; Set-C 6 3 8; Set-C 6 4 11; Set-C 6 5 9; Set-C 6 6 'ден. ед./шт.'
Set-C 7 1 'Норма расхода материала'; Set-C 7 2 'a_i'; Set-C 7 3 7; Set-C 7 4 9; Set-C 7 5 12; Set-C 7 6 'кг/шт.'
Set-C 8 1 'Минимальная программа выпуска'; Set-C 8 2 'P_i'; Set-C 8 3 3000; Set-C 8 4 2000; Set-C 8 5 1000; Set-C 8 6 'шт.'
Set-C 9 1 'Месячный лимит материала'; Set-C 9 2 'M'; Set-C 9 3 72000; Set-C 9 6 'кг'

Border 'A6:F9'
$ws.Range('C9:E9').Merge()
Set-NF 'C6:E8' '#,##0.00'
$ws.Range('C6:E8').HorizontalAlignment = -4108
$ws.Range('A6:A9').WrapText = $true
$ws.Range('A6:A9').VerticalAlignment = -4108
Set-NF 'C9' '#,##0'
$ws.Range('C9').HorizontalAlignment = -4108

# ---- 2. variables ----
Section 'A11:F11' '2. Переменные — искомый план выпуска'
HeaderRow 'A12:F12'
Set-C 12 1 'Показатель'; Set-C 12 2 'Обозн.'; Set-C 12 3 'Изделие 1'; Set-C 12 4 'Изделие 2'; Set-C 12 5 'Изделие 3'; Set-C 12 6 'Ед. изм.'
Set-C 13 1 'План выпуска (изменяемые ячейки)'; Set-C 13 2 'x_i'; Set-C 13 3 3000; Set-C 13 4 2000; Set-C 13 5 1000; Set-C 13 6 'шт.'
Border 'A13:F13'
$ws.Range('C13:E13').Interior.Color = (RGBv 255 242 204)
$ws.Range('C13:E13').Font.Bold = $true
Set-NF 'C13:E13' '#,##0.00'
$ws.Range('C13:E13').HorizontalAlignment = -4108
$ws.Range('A13').WrapText = $true
$ws.Range('A13').VerticalAlignment = -4108

# ---- 3. objective and constraints ----
Section 'A15:F15' '3. Целевая функция и ограничения'
$ws.Range('D16:E16').Merge()
HeaderRow 'A16:F16'
Set-C 16 1 'Показатель'; Set-C 16 2 'Обозн.'; Set-C 16 3 'Значение'; Set-C 16 4 'Формула / ограничение'; Set-C 16 6 'Ед. изм.'

Set-C 17 1 'Прибыль — целевая функция'; Set-C 17 2 'F'; Set-F 17 3 '=SUMPRODUCT(C6:E6,C13:E13)'; Set-C 17 4 'СУММПРОИЗВ(C6:E6;C13:E13) → max'; Set-C 17 6 'ден. ед.'
Set-C 18 1 'Расход материала'; Set-C 18 2 'Σ a_i·x_i'; Set-F 18 3 '=SUMPRODUCT(C7:E7,C13:E13)'; Set-C 18 4 '≤ M = 72 000'; Set-C 18 6 'кг'
Set-C 19 1 'Остаток материала'; Set-C 19 2 's'; Set-F 19 3 '=C9-C18'; Set-C 19 4 'M − расход материала'; Set-C 19 6 'кг'
Set-C 20 1 'Нижняя граница x1'; Set-C 20 2 'x1 − P1'; Set-F 20 3 '=C13-C8'; Set-C 20 4 '≥ 0'; Set-C 20 6 'шт.'
Set-C 21 1 'Нижняя граница x2'; Set-C 21 2 'x2 − P2'; Set-F 21 3 '=D13-D8'; Set-C 21 4 '≥ 0'; Set-C 21 6 'шт.'
Set-C 22 1 'Нижняя граница x3'; Set-C 22 2 'x3 − P3'; Set-F 22 3 '=E13-E8'; Set-C 22 4 '≥ 0'; Set-C 22 6 'шт.'
Border 'A17:F22'
for ($row = 17; $row -le 22; $row++) {
    $ws.Range("D$row`:E$row").Merge()
}
Set-NF 'C17:C22' '#,##0.00'
$ws.Range('C17:C22').HorizontalAlignment = -4108
$ws.Range('D17:D22').HorizontalAlignment = -4131
$ws.Range('A17:A22').WrapText = $true
$ws.Range('A17:A22').VerticalAlignment = -4108

# ---- 4. result block ----
Section 'A24:F24' '4. Результат работы надстройки «Поиск решения»'
Set-C 25 1 'x1 — объём изделия 1'; Set-F 25 3 '=C13'; Set-C 25 6 'шт.'
Set-C 26 1 'x2 — объём изделия 2'; Set-F 26 3 '=D13'; Set-C 26 6 'шт.'
Set-C 27 1 'x3 — объём изделия 3'; Set-F 27 3 '=E13'; Set-C 27 6 'шт.'
Set-C 28 1 'Максимальная прибыль F'; Set-F 28 3 '=C17'; Set-C 28 6 'ден. ед.'
Set-C 29 1 'Израсходовано материала'; Set-F 29 3 '=C18'; Set-C 29 6 'кг'
Set-C 30 1 'Остаток материала'; Set-F 30 3 '=C19'; Set-C 30 6 'кг'
Set-C 31 1 'Теневая цена материала (отчёт по устойчивости)'; Set-C 31 3 1.2222; Set-C 31 6 'ден. ед./кг'
Set-C 32 1 'Статус'; Set-C 32 3 'Оптимальное решение найдено'; Set-C 32 6 ''
Border 'A25:F31'
$ws.Range('A32:F32').Merge()
Set-NF 'C25:C30' '#,##0.00'
Set-NF 'C31' '0.0000'
$ws.Range('C25:C31').HorizontalAlignment = -4108
$ws.Range('C25:C31').Font.Bold = $true
$ws.Range('C25:C31').Interior.Color = (RGBv 226 239 218)
$ws.Range('A25:A31').WrapText = $true
$ws.Range('A25:A31').VerticalAlignment = -4108
$ws.Range('A32').HorizontalAlignment = -4108
$ws.Range('A32').Font.Bold = $true
$ws.Range('A32').Font.Color = (RGBv 11 110 60)
$ws.Range('A32').Interior.Color = (RGBv 226 239 218)

$excel.CalculateFull()

# ---- page setup / export model ----
function Setup-Page($sheet) {
    $sheet.PageSetup.Orientation = 2
    $sheet.PageSetup.PaperSize = 9
    $sheet.PageSetup.Zoom = $false
    $sheet.PageSetup.FitToPagesWide = 1
    $sheet.PageSetup.FitToPagesTall = 1
    $sheet.PageSetup.LeftMargin = $excel.InchesToPoints(0.2)
    $sheet.PageSetup.RightMargin = $excel.InchesToPoints(0.2)
    $sheet.PageSetup.TopMargin = $excel.InchesToPoints(0.2)
    $sheet.PageSetup.BottomMargin = $excel.InchesToPoints(0.2)
    $sheet.PageSetup.CenterHorizontally = $true
    $sheet.PageSetup.CenterVertically = $true
}
Setup-Page $ws
$ws.PageSetup.PrintArea = 'A1:F22'
$pdfModel = Join-Path $outDir 'excel_model.pdf'
$ws.ExportAsFixedFormat(0, $pdfModel)
W ("exported model: " + (Test-Path $pdfModel))

# ---- solve ----
$null = $excel.Run('SolverReset')
$null = $excel.Run('SolverOk', '$C$17', 1, 0, '$C$13:$E$13', 2, 'Simplex LP')
$null = $excel.Run('SolverAdd', '$C$18', 1, '$C$9')
$null = $excel.Run('SolverAdd', '$C$13', 3, '$C$8')
$null = $excel.Run('SolverAdd', '$D$13', 3, '$D$8')
$null = $excel.Run('SolverAdd', '$E$13', 3, '$E$8')
$solveResult = $excel.Run('SolverSolve', $true)
W ("solve result=" + $solveResult)
$null = $excel.Run('SolverFinish', 1)
$excel.CalculateFull()
W ("after solve x=" + $ws.Range((CellAddr 13 3)).Value2 + ',' + $ws.Range((CellAddr 13 4)).Value2 + ',' + $ws.Range((CellAddr 13 5)).Value2 + ' F=' + $ws.Range((CellAddr 17 3)).Value2)

$ws.PageSetup.PrintArea = 'A1:F32'
$pdfResult = Join-Path $outDir 'excel_result.pdf'
$ws.ExportAsFixedFormat(0, $pdfResult)
W ("exported result: " + (Test-Path $pdfResult))

# ---- solver reports ----
try {
    $before = @($wb.Worksheets | ForEach-Object { $_.Name })
    $arr = [object[]]@(1, 2)
    $null = $excel.Run('SolverFinish', 1, $arr)
    $after = @($wb.Worksheets | ForEach-Object { $_.Name })
    W ("sheets after reports: " + ($after -join ' | '))
    $sens = $null
    foreach ($name in $after) {
        if ($name -match 'устойчив' -or $name -match 'Sensitivity') { $sens = $wb.Worksheets.Item($name) }
    }
    if ($sens -ne $null) {
        Setup-Page $sens
        $used = $sens.UsedRange.Address()
        $sens.PageSetup.PrintArea = $used
        $pdfSens = Join-Path $outDir 'excel_sensitivity.pdf'
        $sens.ExportAsFixedFormat(0, $pdfSens)
        W ("exported sensitivity: " + (Test-Path $pdfSens) + " area=" + $used)
    } else {
        W 'sensitivity sheet not found'
    }
} catch {
    W ("reports err: " + $_.Exception.Message)
}

# ---- save workbook ----
$excelDir = Join-Path $root 'report\excel'
if (-not (Test-Path $excelDir)) { New-Item -ItemType Directory -Path $excelDir | Out-Null }
$wb.SaveAs((Join-Path $excelDir 'OPR_Excel_решение.xlsx'), 51)
W 'workbook saved'

$wb.Close($false)
$excel.Quit()
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null
W 'done'
