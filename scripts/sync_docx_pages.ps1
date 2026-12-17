param(
    [string]$DocxPath = (Resolve-Path (Join-Path $PSScriptRoot "..\..\UAS_BDV_RobyRomadany_251012000085_03MKME001.docx")).Path,
    [string]$PageMapOut = (Join-Path $PSScriptRoot "..\results\docx_page_map.json"),
    [string]$ExportPdfOut = ""
)

$ErrorActionPreference = "Stop"

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0

try {
    $doc = $word.Documents.Open($DocxPath)
    $doc.Repaginate()
    $doc.Fields.Update() | Out-Null

    $targets = @(
        "ABSTRACT",
        "ABSTRAK",
        "DAFTAR ISI",
        "DAFTAR GAMBAR DAN DAFTAR TABEL",
        "BAB I",
        "1.1 Latar Belakang",
        "1.2 Rumusan Masalah",
        "1.3 Tujuan Penelitian",
        "1.4 Manfaat Penelitian",
        "BAB II",
        "2.1 Pemrosesan Big Data",
        "2.2 Uji Prasyarat Statistika",
        "2.3 Komparasi Empat Paradigma",
        "2.4 Validasi Statistik",
        "2.5 Arsitektur Poliglot",
        "BAB III",
        "3.1 Jenis Penelitian",
        "3.2 Lingkungan Pengujian",
        "3.3 Pra-Pemrosesan Big Data",
        "3.4 Alat dan Bahan Penelitian",
        "3.5 Perancangan Arsitektur",
        "BAB IV",
        "4.1 Eksplorasi Data",
        "4.2 Penentuan Klaster Optimal",
        "4.3 Validasi Inferensial",
        "4.4 Implementasi Aplikasi",
        "4.5 Rekomendasi Strategis",
        "BAB V",
        "5.1 Kesimpulan",
        "5.2 Saran untuk Pengembangan",
        "DAFTAR PUSTAKA",
        "LAMPIRAN"
    )

    $map = @{}
    $toRoman = {
        param([int]$n)
        $romans = @{1="i"; 2="ii"; 3="iii"; 4="iv"; 5="v"; 6="vi"; 7="vii"; 8="viii"}
        if ($romans.ContainsKey($n)) { return $romans[$n] }
        return "$n"
    }

    foreach ($p in $doc.Paragraphs) {
        $txt = ($p.Range.Text -replace "[\r\a\n]+", " ").Trim()
        if ([string]::IsNullOrWhiteSpace($txt)) { continue }

        # Skip TOC & Daftar Gambar/Tabel lines (they contain tab characters)
        if ($p.Range.Text.Contains("`t")) { continue }

        $secIdx = $p.Range.Sections.Item(1).Index
        $pgNum = [int]$p.Range.Information(3) # wdActiveEndPageNumber = 3 (section-adjusted? check Information(1) vs (3))
        $adjNum = [int]$p.Range.Information(1) # wdActiveEndAdjustedPageNumber = 1

        $pgStr = if ($secIdx -eq 1) { & $toRoman $adjNum } else { "$adjNum" }

        foreach ($t in $targets) {
            if ($txt.StartsWith($t) -and -not $map.ContainsKey($t)) {
                $map[$t] = $pgStr
            }
        }
        if ($txt -match '^(Gambar\s+\d+\.\s*\d+|Gambar\s+L\.\s*1|Tabel\s+\d+\.\s*\d+)') {
            $k = $matches[1]
            if (-not $map.ContainsKey($k)) {
                $map[$k] = $pgStr
            }
        }
    }

    $map | ConvertTo-Json -Depth 3 | Set-Content -Path $PageMapOut -Encoding UTF8
    Write-Output "Saved page map to $PageMapOut ($($map.Count) entries)"

    if (-not [string]::IsNullOrWhiteSpace($ExportPdfOut)) {
        $pdfDir = Split-Path -Parent $ExportPdfOut
        if (-not (Test-Path $pdfDir)) { New-Item -ItemType Directory -Force -Path $pdfDir | Out-Null }
        $doc.Save()
        $doc.ExportAsFixedFormat($ExportPdfOut, 17) # wdExportFormatPDF = 17
        Write-Output "Exported PDF to $ExportPdfOut"
    }

    $doc.Close($false)
}
finally {
    $word.Quit()
}
