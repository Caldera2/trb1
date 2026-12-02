#ifndef ORB_RECONCILIATION_CLOCK_MQH
#define ORB_RECONCILIATION_CLOCK_MQH

ulong ORB_ReconciliationClockMs()
{
   // Historical tests advance by broker time, independently of host speed.
   // Live reconciliation remains bounded if a broker timestamp stalls.
   if(MQLInfoInteger(MQL_TESTER)) return (ulong)TimeCurrent()*1000;
   return GetTickCount64();
}

#endif
