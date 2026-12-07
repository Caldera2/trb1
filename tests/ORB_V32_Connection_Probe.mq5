#property strict
// Read-only MT5 probe. Use different startup configs for the isolated reconnect test.
input bool InpExpectedConnected=true;
void OnStart()
{
   int connected=0,disconnected=0;
   for(int i=0;i<15 && !IsStopped();i++)
   {
      if(TerminalInfoInteger(TERMINAL_CONNECTED)) connected++;
      else disconnected++;
      Sleep(1000);
   }
   bool result=InpExpectedConnected ? connected>0 : connected==0 && disconnected>0;
   PrintFormat("TRB1_V32_CONNECTION expected=%s connected=%d disconnected=%d result=%s",
               InpExpectedConnected ? "online" : "offline",connected,disconnected,result ? "PASS" : "FAIL");
}
