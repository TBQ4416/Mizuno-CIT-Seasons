from common import *
import imageio_ffmpeg as ff, numpy as np
exe=ff.get_ffmpeg_exe()
film=OUT/'Mizuno_Seasons_Tour.mp4'; work=WORK/'film'
master=work/'tour-hq.mp4'
def run(*cmd):
 return subprocess.run([exe,'-hide_banner','-loglevel','error','-xerror','-y',*map(str,cmd)],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS).stdout
def smaller():
 if not master.is_file():
  assert sha(film)=='8f4c1ed08f6e6f48bf7c432afa5b598a440ba4605c916a733aad54b0dab7a9d9'
  os.link(film,master)
 p=work/'smaller.mp4'
 run('-i',master,'-vf','hqdn3d=1.4:1.2:1.45:1.1,format=yuv420p','-c:v','libx264','-preset','slow','-crf','20','-threads','5','-maxrate','16500k','-bufsize','32500k','-c:a','copy','-movflags','+faststart',p)
 return p
def inspect(p):
 reader=ff.read_frames(str(p),pix_fmt='rgb24',output_params=['-vf','scale=240:135:flags=area','-threads','3'],input_params=['-xerror'])
 # ff.read_frames handles scaling differently between versions; explicitly read low-res RGB for the QA sequence instead.
 meta=next(reader);reader.close()
 print(meta,flush=True)
 assert tuple(meta['source_size'])==(1920,1080) and abs(meta['fps']-24)<.1 and 59.4<meta['duration']<59.6
 raw=run('-threads','3','-i',p,'-vf','scale=240:136:flags=area','-f','rawvideo','-pix_fmt','rgb24','pipe:1')
 a=np.frombuffer(raw,'u1').reshape((-1,136,240,3))
 assert len(a)==1427
 samples=np.frombuffer(run('-i',p,'-map','0:a','-ar','44100','-ac','2','-f','f32le','pipe:1'),'<f4').reshape((-1,2))
 assert abs(len(samples)/44100-len(a)/24)<.04
 assert np.max(abs(samples))<1 and np.isfinite(samples).all()
 brightness=a.mean((1,2,3));z=np.where(brightness<22)[0]
 assert not ((z>10)&(z<1407)).any()
 delta=np.mean(np.abs(np.diff(a.astype(np.int16),axis=0)),axis=(1,2,3))
 assert float(delta[7:-14].min())>.10
 stats={'file':p.name,'bytes':p.stat().st_size,'seconds':len(a)/24,'frames':len(a),'samples':len(samples),'peak':float(np.max(np.abs(samples))),'rms':float(np.sqrt(np.mean(samples**2))),'fps':24,'video':meta['codec'],'sha256':sha(p)}
 print(stats,flush=True)
 # A QA contact sheet of the twenty independent camera takes.
 frames=[int(x.split()[2])for x in (work/'export.log').read_text('utf-8-sig').splitlines()if x and x[0].isdigit() and len(x.split())==5]
 assert len(frames)==20 and sum(frames)==len(a)
 im=Image.new('RGB',(4*240,5*136));start=0
 for k,n in enumerate(frames):
  im.paste(Image.fromarray(a[start+n//2]),(240*(k%4),136*(k//4)));start+=n
 im.save(work/'sequence.png')
 save(work/'movie-proof.json',stats)
if __name__=='__main__':
 if 'trim'in sys.argv:
  small=smaller();inspect(small)
  print('candidate',small,flush=True)
 elif 'verify'in sys.argv:inspect(work/'smaller.mp4')
 else:inspect(film)

