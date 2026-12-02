param(
  [Parameter(Mandatory=$true)][string]$Pdf,
  [Parameter(Mandatory=$true)][string]$OutPng,
  [int]$Page = 0,
  [int]$Width = 700
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$null = [Windows.Data.Pdf.PdfPageRenderOptions, Windows.Data.Pdf, ContentType = WindowsRuntime]

$metodos = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asTaskOp = ($metodos | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asTaskAction = ($metodos | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]

function Await($op, [Type]$tipo) {
    $t = $asTaskOp.MakeGenericMethod($tipo).Invoke($null, @($op))
    try { $t.Wait(-1) | Out-Null } catch {
        $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }
        throw $e.Message
    }
    return $t.Result
}

$bytes = [System.IO.File]::ReadAllBytes($Pdf)
$entrada = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
$escritor = New-Object Windows.Storage.Streams.DataWriter($entrada)
$escritor.WriteBytes($bytes)
Await ($escritor.StoreAsync()) ([uint32]) | Out-Null
$escritor.DetachStream() | Out-Null
$entrada.Seek(0)

$doc = Await ([Windows.Data.Pdf.PdfDocument]::LoadFromStreamAsync($entrada)) ([Windows.Data.Pdf.PdfDocument])
Write-Output ("PAGINAS=" + $doc.PageCount)
$pagina = $doc.GetPage([uint32]$Page)
Write-Output ("TAMANO=" + $pagina.Size.Width + "x" + $pagina.Size.Height)

$salida = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
$opciones = New-Object Windows.Data.Pdf.PdfPageRenderOptions
$opciones.DestinationWidth = [uint32]$Width
$accion = $pagina.RenderToStreamAsync($salida, $opciones)
$tarea = $asTaskAction.Invoke($null, @($accion))
$tarea.Wait(-1) | Out-Null

$salida.Seek(0)
$lector = New-Object Windows.Storage.Streams.DataReader($salida)
Await ($lector.LoadAsync([uint32]$salida.Size)) ([uint32]) | Out-Null
$b2 = New-Object byte[] $salida.Size
$lector.ReadBytes($b2)
[System.IO.File]::WriteAllBytes($OutPng, $b2)
Write-Output ("PNG=" + $b2.Length)
