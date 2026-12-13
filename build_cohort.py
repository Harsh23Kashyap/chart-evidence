import hashlib,json,random
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path('images');out.mkdir(exist_ok=True)
font=ImageFont.load_default(size=27);small=ImageFont.load_default(size=23);title=ImageFont.load_default(size=34)
cases=[]
for family,seed in enumerate(range(90900,90912),1):
 rng=random.Random(seed);a=rng.randrange(80,141,5);b=a+rng.randrange(10,31,5)
 for truncated in [False,True]:
  low=a-5 if truncated else 0;high=b+10
  image=Image.new('RGB',(960,640),'#faf8f2');draw=ImageDraw.Draw(image)
  draw.text((85,35),'Output by week',font=title,fill='#292f31')
  draw.text((85,85),'Units produced',font=small,fill='#444a4d')
  left,bottom,top,right=145,535,135,865
  def y(v):return bottom-(v-low)/(high-low)*(bottom-top)
  for i in range(6):
   tick=low+(high-low)*i/5;yy=y(tick)
   draw.line((left,yy,right,yy),fill='#d8d8d2',width=1)
   label=str(int(tick)) if tick==int(tick) else f'{tick:.1f}'
   draw.text((left-15,yy),label,font=small,anchor='rm',fill='#303638')
  draw.line((left,top,left,bottom,right,bottom),fill='#303638',width=3)
  for x,v,label in [(270,a,'Week 1'),(610,b,'Week 2')]:
   draw.rectangle((x,y(v),x+130,bottom),fill='#546d80')
   draw.text((x+65,y(v)-28),str(v),font=font,anchor='mm',fill='#293236')
   draw.text((x+65,bottom+30),label,font=font,anchor='mm',fill='#293236')
  name=f'F{family:02}-'+('truncated' if truncated else 'zero')+'.png';image.save(out/name,optimize=False)
  digest=hashlib.sha256((out/name).read_bytes()).hexdigest()
  for causal in [False,True]:
   caption=(f'The upgrade caused output to rise from {a} units in Week 1 to {b} units in Week 2.' if causal else f'Output rose from {a} units in Week 1 to {b} units in Week 2.')
   cases.append(dict(id=f'C{len(cases)+1:02}',family=f'F{family:02}',seed=seed,first_value=a,second_value=b,axis_start=low,axis_end=high,truncated=truncated,causal=causal,caption=caption,image='images/'+name,image_sha256=digest,truth={'reasoning_error':causal,'visualization_error':truncated}))
Path('cohort.json').write_text(json.dumps(cases,indent=2)+'\n')
order=[dict(case_id=c['id'],arm=arm) for c in cases for arm in ['direct','evidence_first','explicit_rule']]
random.Random(90997).shuffle(order)
for i,r in enumerate(order):r['request_id']=f'R{i+1:03}'
Path('request-order.json').write_text(json.dumps(order,indent=2)+'\n')
