# Rank immediate children without following junctions or symlinks.
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $Path,
    [ValidateRange(1, 10000)]
    [int] $Top = 15
)

$ErrorActionPreference = 'Stop'
$root = Get-Item -LiteralPath $Path -Force
if ($root -isnot [System.IO.DirectoryInfo] -or $root.FullName.StartsWith('\\')) {
    throw 'Choose a local directory.'
}
for ($parent = $root; $null -ne $parent; $parent = $parent.Parent) {
    if ($parent.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw "Refusing to scan through $($parent.FullName)"
    }
}

$skipped = 0
$unreadable = 0
$rows = foreach ($child in $root.GetFileSystemInfos()) {
    $pending = [Collections.Generic.Stack[IO.FileSystemInfo]]::new()
    $pending.Push($child)
    $bytes = 0L
    $errorsBefore = $unreadable
    $linksBefore = $skipped
    while ($pending.Count) {
        $item = $pending.Pop()
        try {
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                $skipped++
            } elseif ($item -is [IO.DirectoryInfo]) {
                foreach ($entry in $item.EnumerateFileSystemInfos()) {
                    $pending.Push($entry)
                }
            } else {
                $bytes += $item.Length
            }
        } catch [UnauthorizedAccessException], [IO.IOException] {
            $unreadable++
        }
    }
    [pscustomobject]@{
        Path = $child.FullName
        Bytes = $bytes
        GiB = [math]::Round($bytes / 1GB, 3)
        SkippedLinks = $skipped - $linksBefore
        ReadErrors = $unreadable - $errorsBefore
    }
}
if ($unreadable -or $skipped) {
    Write-Warning "Partial scan. Skipped $skipped reparse points and encountered $unreadable read errors."
}
$rows | Sort-Object Bytes -Descending | Select-Object -First $Top
