from core import *
TITLE='Distributed CDC and database replication engine'



def demo(root):
    c=CDC(root); c.put('x','one'); c.put('y','two'); first=c.replicate(); c.put('x','updated'); c.delete('y'); c.close(); c=CDC(root); second=c.replicate(); retry=c.replicate(); view=c.view(); c.close(); assert (first,second,retry,view)==(2,2,0,{'x':'updated'}); return {'initial_changes':first,'resumed_changes':second,'replay_changes':retry,'replica':view}
