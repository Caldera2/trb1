"""Offline calculator for read-only F3 inspection; does not connect to MT5."""
import argparse,struct

def namespace(server,symbol,account,magic):
    identity=f'{server}|{symbol}|{account}|{magic}'
    data=identity.encode('utf-16-le')
    first=2166136261;second=5381
    for character in struct.unpack('<'+'H'*(len(data)//2),data):
        first=((first^character)*16777619)&0xffffffff
        second=(second*33+character)&0xffffffff
    return f'O{first:08X}{second:08X}.'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--server',required=True);p.add_argument('--symbol',required=True)
    p.add_argument('--account',required=True,type=int);p.add_argument('--magic',required=True,type=int)
    p.add_argument('--date',help='Broker date YYYYMMDD, for exact F3 keys')
    a=p.parse_args();prefix=namespace(a.server,a.symbol,a.account,a.magic)
    print('Live namespace:',prefix)
    if a.date:
        for field in ['E','H','HC']:print(field+' key:',prefix+field+a.date)
        print('Session count:',prefix+'CORB|0|'+a.date)
    print('Position keys:',prefix+'P<POSITION_IDENTIFIER>R / E / B')
