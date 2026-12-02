#ifndef ORB_RECOVERY_GRACE_MQH
#define ORB_RECOVERY_GRACE_MQH

const int ORB_RECOVERY_GRACE_SECONDS=30;

bool ORB_RecoveryGraceActive(const ulong now_ms,const double stop_loss,ulong &started_ms)
{
   if(stop_loss<=0) return false;
   // GetTickCount64 is monotonic for the lifetime of the operating system.
   // If it moved backwards, the system restarted; begin a fresh bounded wait.
   if(started_ms==0 || now_ms<started_ms) started_ms=now_ms;
   return now_ms>=started_ms && now_ms-started_ms<(ulong)ORB_RECOVERY_GRACE_SECONDS*1000;
}

#endif
