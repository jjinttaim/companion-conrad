import json, sys
src = open('/tmp/s3d/old-live.js', encoding='utf-8').read()
P = [
 ('U.capY=U.cap.position.y,A.updateMatrixWorld(!0);let j=new $t,',
  'U.capY=U.cap.position.y,A.updateMatrixWorld(!0),U.bounds=new $t().setFromObject(A);for(let __p of U.parts)__p.o.position.copy(__p.base).add(__p.off);A.updateMatrixWorld(!0),U.bounds.union(new $t().setFromObject(A));for(let __p of U.parts)__p.o.position.copy(__p.base);A.updateMatrixWorld(!0),U.bounds.expandByScalar(.06),U.bc=U.bounds.getCenter(new z),U.br=U.bounds.getSize(new z).length()/2;let j=new $t,'),
 ('t.lookAt(Ze),t.updateMatrixWorld(),!L)return;',
  't.lookAt(Ze),t.updateMatrixWorld(),!L)return;{let __n=Math.max(.01,U.bounds.distanceToPoint(t.position)*.7),__f=Math.max(__n*2,t.position.distanceTo(U.bc)+U.br*1.1);(Math.abs(__n-t.near)>1e-4||Math.abs(__f-t.far)>.001)&&(t.near=__n,t.far=__f,t.updateProjectionMatrix())}'),
 ('function De(){K=hl.clientWidth,Q=hl.clientHeight,nn.setPixelRatio(Math.min(window.devicePixelRatio||1,2)),nn.setSize(K,Q,!1),',
  'let __lastSize="";function De(){K=hl.clientWidth,Q=hl.clientHeight;let __dpr=Math.min(window.devicePixelRatio||1,2),__sz=K+"x"+Q+"@"+__dpr,__rs=__sz!==__lastSize;__rs&&(__lastSize=__sz,nn.setPixelRatio(__dpr),nn.setSize(K,Q,!1)),'),
 ('ui=!0}wh=De,',
  'ui=!0,__rs&&L&&(Ne(performance.now()/1e3),nn.render(i,t))}wh=De,'),
]
out = src
for o, n in P:
    assert out.count(o) == 1, o
    out = out.replace(o, n)
open('/tmp/patchwork/patched.js', 'w', encoding='utf-8').write(out)
json.dump([{'old_text': o, 'new_text': n} for o, n in P], open('/tmp/patchwork/edits.json', 'w'), ensure_ascii=False)
# debug variant: expose objects and a camera hook
dbg = out.replace('U.br=U.bounds.getSize(new z).length()/2;let j=new $t,', 'U.br=U.bounds.getSize(new z).length()/2;window.__dbg={THREE:{Vector3:z,Box3:$t},scene:i,camera:t,renderer:nn,model:A};let j=new $t,', 1)
dbg = dbg.replace('t.lookAt(Ze),t.updateMatrixWorld(),!L)return;', 't.lookAt(Ze),t.updateMatrixWorld(),window.__camHook&&(window.__camHook(t),t.updateMatrixWorld()),!L)return;', 1)
dbg = dbg.replace('function De(){', 'function De(){window.__layoutN=(window.__layoutN||0)+1;', 1)
open('/tmp/patchwork/patched-dbg.js', 'w', encoding='utf-8').write(dbg)
print('ok', len(src), len(out), len(dbg))
