# This helper is opt-in and only controls the installed MT5 app's non-loopback traffic.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Compile', 'Check', 'Probe', 'Block', 'Standby')][string] $Mode,
    [int] $TargetPid,
    [int] $ControllerPid,
    [string] $SignalDirectory,
    [ValidateRange(1, 90)][int] $Seconds = 60,
    [ValidateRange(30, 240)][int] $StandbySeconds = 180
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not [Environment]::Is64BitProcess) { throw 'Use 64-bit PowerShell.' }

function Get-PinnedTerminal([int] $ExpectedId) {
    $candidates = @(Get-Process -Name terminal64 -ErrorAction SilentlyContinue)
    if ($ExpectedId -le 0 -or $candidates.Count -ne 1 -or
        $candidates[0].Id -ne $ExpectedId -or $candidates[0].Path -ine $pinnedPath) {
        throw 'Expected exactly one running MT5 process at the pinned installed path and PID.'
    }
    $null = $candidates[0].Handle
    return $candidates[0]
}

if ($Mode -ne 'Compile') {
    $principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Temporary MT5 WFP filtering requires an already elevated Windows process.'
    }
    $pinnedPath = Join-Path ([Environment]::GetFolderPath('ProgramFiles')) 'MetaTrader 5\terminal64.exe'
    $target = Get-PinnedTerminal $TargetPid
}

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public sealed class Trb1Mt5NetworkFilter : IDisposable
{
    private static readonly Guid[] Layers = {
        new Guid("c38d57d1-05a7-4c33-904f-7fbceee60e82"), // ALE_AUTH_CONNECT_V4
        new Guid("4a72393b-319f-44bc-84c3-ba54dcb3b6b4"), // ALE_AUTH_CONNECT_V6
        new Guid("e1cd9fe7-f4b5-4273-96c0-592e487b8650"), // ALE_AUTH_RECV_ACCEPT_V4
        new Guid("a3b42c97-9f04-4672-b87e-cee9c483257f")  // ALE_AUTH_RECV_ACCEPT_V6
    };
    private static readonly Guid AppId = new Guid("d78e1e87-8644-4ea5-9437-d809ecefc971");
    private static readonly Guid Protocol = new Guid("3971ef2b-623e-4f9a-8cb1-6e79b806b9a7");
    private static readonly Guid Flags = new Guid("632ce23b-5167-435c-86d7-e903684aa80c");
    private static readonly Guid Universal = new Guid("eebecc03-ced4-4380-819a-2734397b2b74");
    private const uint DynamicSession = 1, RpcAuthWinNt = 10, FwpBlock = 0x1001;
    private const uint FwpUint8 = 1, FwpUint32 = 3, FwpByteBlob = 12, ClearActionRight = 8;
    private const uint Equal = 0, FlagsNoneSet = 8, IsLoopback = 1;
    private const uint FilterNotFound = 0x80320003;
    private readonly ulong[] filterIds = new ulong[8];
    private IntPtr engine;

    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    private struct Display { public string Name; public string Description; }
    [StructLayout(LayoutKind.Sequential)]
    private struct Session
    {
        public Guid Key; public Display Display; public uint Flags, Timeout, ProcessId;
        public IntPtr Sid, Username; public int KernelMode;
    }
    [StructLayout(LayoutKind.Sequential)]
    private struct Blob { public uint Size; public IntPtr Data; }
    [StructLayout(LayoutKind.Explicit)]
    private struct Operand
    {
        [FieldOffset(0)] public byte Byte;
        [FieldOffset(0)] public uint UInt;
        [FieldOffset(0)] public IntPtr Pointer;
    }
    [StructLayout(LayoutKind.Sequential)]
    private struct Value { public uint Type; public Operand Data; }
    [StructLayout(LayoutKind.Sequential)]
    private struct Condition { public Guid Key; public uint Match; public Value Value; }
    [StructLayout(LayoutKind.Sequential)]
    private struct Action { public uint Type; public Guid Key; }
    [StructLayout(LayoutKind.Explicit)]
    private struct Context
    {
        [FieldOffset(0)] public ulong Raw;
        [FieldOffset(0)] public Guid Key;
    }
    [StructLayout(LayoutKind.Sequential)]
    private struct Filter
    {
        public Guid Key; public Display Display; public uint Flags; public IntPtr ProviderKey;
        public Blob ProviderData; public Guid Layer, SubLayer; public Value Weight;
        public uint ConditionCount; public IntPtr Conditions; public Action Action;
        public Context Context; public IntPtr Reserved; public ulong Id; public Value EffectiveWeight;
    }

    [DllImport("fwpuclnt.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    private static extern uint FwpmEngineOpen0(string server, uint auth, IntPtr identity, ref Session session, out IntPtr handle);
    [DllImport("fwpuclnt.dll")]
    private static extern uint FwpmEngineClose0(IntPtr handle);
    [DllImport("fwpuclnt.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    private static extern uint FwpmGetAppIdFromFileName0(string path, out IntPtr id);
    [DllImport("fwpuclnt.dll")]
    private static extern void FwpmFreeMemory0(ref IntPtr pointer);
    [DllImport("fwpuclnt.dll")]
    private static extern uint FwpmTransactionBegin0(IntPtr handle, uint flags);
    [DllImport("fwpuclnt.dll")]
    private static extern uint FwpmTransactionCommit0(IntPtr handle);
    [DllImport("fwpuclnt.dll")]
    private static extern uint FwpmTransactionAbort0(IntPtr handle);
    [DllImport("fwpuclnt.dll")]
    private static extern uint FwpmFilterAdd0(IntPtr handle, ref Filter filter, IntPtr security, out ulong id);
    [DllImport("fwpuclnt.dll")]
    private static extern uint FwpmFilterGetById0(IntPtr handle, ulong id, out IntPtr filter);

    public static void AssertLayout()
    {
        if (IntPtr.Size != 8 || Marshal.SizeOf(typeof(Session)) != 72 ||
            Marshal.SizeOf(typeof(Condition)) != 40 || Marshal.SizeOf(typeof(Filter)) != 200 ||
            Marshal.OffsetOf(typeof(Filter), "Conditions").ToInt32() != 120 ||
            Marshal.OffsetOf(typeof(Filter), "EffectiveWeight").ToInt32() != 184)
            throw new InvalidOperationException("WFP structures do not match the Windows x64 ABI.");
    }

    private static void Require(uint status, string operation)
    {
        if (status != 0)
            throw new InvalidOperationException(operation + " failed (0x" + status.ToString("X8") + ").");
    }

    public Trb1Mt5NetworkFilter(string path, bool activate)
    {
        AssertLayout();
        var session = new Session { Display = new Display { Name = "TRB1 demo connection test" },
                                    Flags = DynamicSession, Timeout = 2000 };
        Require(FwpmEngineOpen0(null, RpcAuthWinNt, IntPtr.Zero, ref session, out engine), "FwpmEngineOpen0");
        IntPtr app = IntPtr.Zero, buffer = IntPtr.Zero;
        try
        {
            Require(FwpmGetAppIdFromFileName0(path, out app), "FwpmGetAppIdFromFileName0");
            Require(FwpmTransactionBegin0(engine, 0), "FwpmTransactionBegin0");
            int size = Marshal.SizeOf(typeof(Condition));
            buffer = Marshal.AllocHGlobal(size * 3);
            Marshal.StructureToPtr(new Condition { Key = AppId, Match = Equal,
                Value = new Value { Type = FwpByteBlob, Data = new Operand { Pointer = app } } }, buffer, false);
            Marshal.StructureToPtr(new Condition { Key = Flags, Match = FlagsNoneSet,
                Value = new Value { Type = FwpUint32, Data = new Operand { UInt = IsLoopback } } },
                IntPtr.Add(buffer, size), false);
            int filterIndex = 0;
            foreach (byte transport in new byte[] { 6, 17 })
            {
                Marshal.StructureToPtr(new Condition { Key = Protocol, Match = Equal,
                    Value = new Value { Type = FwpUint8, Data = new Operand { Byte = transport } } },
                    IntPtr.Add(buffer, size * 2), false);
                foreach (Guid layer in Layers)
                {
                    var filter = new Filter { Key = Guid.NewGuid(), Flags = ClearActionRight,
                        Display = new Display { Name = "TRB1 MT5 demo temporary network block" },
                        Layer = layer, SubLayer = Universal, ConditionCount = 3, Conditions = buffer,
                        Action = new Action { Type = FwpBlock } };
                    Require(FwpmFilterAdd0(engine, ref filter, IntPtr.Zero, out filterIds[filterIndex]), "FwpmFilterAdd0");
                    filterIndex++;
                }
            }
            if (activate)
                Require(FwpmTransactionCommit0(engine), "FwpmTransactionCommit0");
            else
                Require(FwpmTransactionAbort0(engine), "FwpmTransactionAbort0");
        }
        catch
        {
            Dispose();
            throw;
        }
        finally
        {
            if (buffer != IntPtr.Zero) Marshal.FreeHGlobal(buffer);
            if (app != IntPtr.Zero) FwpmFreeMemory0(ref app);
        }
    }

    public void Dispose()
    {
        if (engine == IntPtr.Zero) return;
        Require(FwpmEngineClose0(engine), "FwpmEngineClose0");
        engine = IntPtr.Zero;
    }

    public int FilterCount { get { return filterIds.Length; } }

    public int CountAbsentFilters()
    {
        if (engine != IntPtr.Zero)
            throw new InvalidOperationException("Close the dynamic filter session before verifying its removal.");
        var query = new Session { Display = new Display { Name = "TRB1 read-only filter removal check" },
                                  Timeout = 2000 };
        IntPtr reader;
        Require(FwpmEngineOpen0(null, RpcAuthWinNt, IntPtr.Zero, ref query, out reader), "FwpmEngineOpen0 query");
        try
        {
            int absent = 0;
            foreach (ulong id in filterIds)
            {
                if (id == 0) throw new InvalidOperationException("The WFP filter identifier is missing.");
                IntPtr found;
                uint status = FwpmFilterGetById0(reader, id, out found);
                if (found != IntPtr.Zero) FwpmFreeMemory0(ref found);
                if (status == FilterNotFound) absent++;
                else Require(status, "FwpmFilterGetById0");
            }
            return absent;
        }
        finally
        {
            Require(FwpmEngineClose0(reader), "FwpmEngineClose0 query");
        }
    }
}
'@
[Trb1Mt5NetworkFilter]::AssertLayout()

if ($Mode -eq 'Compile') { 'WFP helper compile and Windows x64 layout passed'; return }
if ($Mode -eq 'Check') { 'Elevated token and pinned MT5 process verified'; return }
if ($Mode -eq 'Probe') {
    $probe = [Trb1Mt5NetworkFilter]::new($pinnedPath, $false)
    $probe.Dispose()
    'WFP filter transaction validated and aborted'
    return
}

if ($ControllerPid -le 0 -or $ControllerPid -eq $TargetPid -or -not $SignalDirectory) {
    throw 'WFP coordination requires an independent controller PID and a private existing signal directory.'
}
$controller = Get-Process -Id $ControllerPid
$null = $controller.Handle
if ($controller.SessionId -ne $target.SessionId) { throw 'The controller and MT5 must share an interactive session.' }
$signalFolder = Get-Item -LiteralPath $SignalDirectory
if (-not $signalFolder.PSIsContainer -or ($signalFolder.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Use a private, existing signal directory on this machine.'
}
$directory = $signalFolder.FullName
$probePath = Join-Path $directory 'probe-ok.json'
$requestPath = Join-Path $directory 'block-request.json'
$readyPath = Join-Path $directory 'block-ready.json'
$releasePath = Join-Path $directory 'block-release.request'
$releasedPath = Join-Path $directory 'block-released.json'
foreach ($signal in @($probePath, $requestPath, $readyPath, $releasePath, $releasedPath)) {
    if ((Test-Path -LiteralPath $signal) -or (Test-Path -LiteralPath ($signal + '.tmp'))) {
        throw 'Use a fresh private signal directory.'
    }
}

function Write-FaultSignal([string] $Path, [string] $Event, [string] $Reason, [hashtable] $Evidence) {
    $row = @{ event = $Event; reason = $Reason; target_pid = $TargetPid; helper_pid = $PID;
        controller_pid = $ControllerPid; utc = [DateTime]::UtcNow.ToString('o') }
    if ($Evidence) {
        foreach ($name in $Evidence.Keys) { $row[$name] = $Evidence[$name] }
    }
    $temp = $Path + '.tmp'
    $bytes = [Text.Encoding]::UTF8.GetBytes(($row | ConvertTo-Json -Compress))
    $stream = [IO.File]::Open($temp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $stream.Write($bytes, 0, $bytes.Length) } finally { $stream.Dispose() }
    [IO.File]::Move($temp, $Path)
}

if ($Mode -eq 'Standby') {
    $probe = [Trb1Mt5NetworkFilter]::new($pinnedPath, $false)
    $probe.Dispose()
    Write-FaultSignal $probePath 'probe_ok' 'filter_transaction_validated_and_aborted'
    $standby = [Diagnostics.Stopwatch]::StartNew()
    while (-not (Test-Path -LiteralPath $requestPath -PathType Leaf)) {
        if ($controller.HasExited -or $standby.Elapsed.TotalSeconds -ge $StandbySeconds -or
            (Test-Path -LiteralPath $releasePath -PathType Leaf)) { return }
        Start-Sleep -Milliseconds 150
    }
    $requestFile = Get-Item -LiteralPath $requestPath
    if ($requestFile.Length -gt 4096 -or ($requestFile.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Invalid block request file.'
    }
    $request = Get-Content -LiteralPath $requestPath -Raw | ConvertFrom-Json
    if ([int] $request.controller_pid -ne $ControllerPid) { throw 'The block request names a different controller.' }
    $TargetPid = [int] $request.target_pid
    $target = Get-PinnedTerminal $TargetPid
    if ($target.SessionId -ne $controller.SessionId) { throw 'The requested MT5 process is in another session.' }
}

if ($controller.HasExited -or $target.HasExited -or (Test-Path -LiteralPath $releasePath -PathType Leaf)) {
    throw 'The network fault was withdrawn before the filters were activated.'
}
$watch = [Diagnostics.Stopwatch]::StartNew()
$reason = 'watchdog_limit'
$filter = [Trb1Mt5NetworkFilter]::new($pinnedPath, $true)
try {
    Write-FaultSignal $readyPath 'active' 'eight_ipv4_ipv6_tcp_udp_app_only_filters'
    while ($watch.Elapsed.TotalSeconds -lt $Seconds) {
        if ($controller.HasExited) { $reason = 'controller_exit'; break }
        if ($target.HasExited) { $reason = 'target_exit'; break }
        if (Test-Path -LiteralPath $releasePath -PathType Leaf) { $reason = 'controller_release'; break }
        Start-Sleep -Milliseconds 150
    }
} finally {
    $filter.Dispose()
    $evidence = @{ utc = [DateTime]::UtcNow.ToString('o'); filter_id_count = $filter.FilterCount;
        absent_filter_id_count = $null; filter_attestation = 'unavailable' }
    try {
        $evidence.absent_filter_id_count = $filter.CountAbsentFilters()
        $evidence.filter_attestation = if ($evidence.absent_filter_id_count -eq $evidence.filter_id_count) {
            'all_absent'
        } else { 'filters_still_present' }
    } catch {
        $evidence.filter_attestation_error = $_.Exception.GetBaseException().Message
    }
    Write-FaultSignal $releasedPath 'released' $reason $evidence
}
