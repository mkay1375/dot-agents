# Rank immediate children without following junctions or symlinks.
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $Path,
    [ValidateRange(1, 10000)]
    [int] $Top = 15
)

$ErrorActionPreference = 'Stop'
if ($Path -notmatch '^[a-z]:[\\/]') {
    throw 'Choose an absolute local path with a drive letter.'
}
$drive = [IO.DriveInfo]::new($Path.Substring(0, 3))
if ($drive.DriveType -notin 'Fixed', 'Removable', 'Ram') {
    throw 'Choose a local storage drive.'
}
$mappings = & "$env:SystemRoot\System32\subst.exe"
if ($LASTEXITCODE -ne 0 -or ($mappings -match ('^' + $Path.Substring(0, 2)))) {
    throw 'Use the underlying local drive path instead of a substituted drive.'
}
$root = [IO.DirectoryInfo]::new($Path)
$chain = [Collections.Generic.Stack[IO.DirectoryInfo]]::new()
for ($parent = $root; $null -ne $parent; $parent = $parent.Parent) {
    $chain.Push($parent)
}
foreach ($directory in $chain) {
    if (!$directory.Exists -or ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Refusing to scan through $($directory.FullName)"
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
            if ($item -is [IO.DirectoryInfo]) {
                $item.Refresh()
                if (!$item.Exists) {
                    $unreadable++
                    continue
                }
            }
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
