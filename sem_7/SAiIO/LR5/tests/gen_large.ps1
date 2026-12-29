# Генерация большого теста производительности: цепочка 1 -> 2 -> ... -> n
# с дугами длины 100 плюс одна нулевая дуга 1 -> n.
# Наидлиннейший путь — цепочка, его длина 100 * (n - 1).
param(
    [int]$N = 100000
)

$ErrorActionPreference = 'Stop'

$edges = [System.Text.StringBuilder]::new()
for ($i = 1; $i -lt $N; $i++) {
    if ($i -gt 1) { [void]$edges.Append(',') }
    [void]$edges.Append("[$i, $($i + 1), 100]")
}
[void]$edges.Append(",[1, $N, 0]")
$m = $N  # (N - 1) рёбер цепочки + 1 нулевая дуга

$json = @"
{
  "n": $N,
  "m": $m,
  "edges": [$edges],
  "s": 1,
  "t": $N
}
"@

$utf8NoBom = [System.Text.UTF8Encoding]::new($false)

$jsonPath = Join-Path $PSScriptRoot 'large.json'
[System.IO.File]::WriteAllText($jsonPath, $json, $utf8NoBom)

# Ожидаемый вывод: длина цепочки, сама цепочка и длины её дуг.
$total = 100 * ($N - 1)
$expected = @(
    "Максимальная длина пути: $total",
    ("Путь: " + ((1..$N) -join ' -> ')),
    ("Длины дуг: " + ((@(100) * ($N - 1)) -join ', '))
)

$expectedPath = Join-Path $PSScriptRoot 'large.expected.txt'
[System.IO.File]::WriteAllText($expectedPath, ($expected -join "`n") + "`n", $utf8NoBom)

Write-Host "Сгенерировано: $jsonPath (n = $N, m = $m)"
Write-Host "Ожидаемый вывод: $expectedPath"
