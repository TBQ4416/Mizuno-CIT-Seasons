"""Compile JSON UI, click geometry and guide routes from the offline atlas."""
from io import BytesIO
import json
from PIL import Image, ImageDraw

from common import js, save
from noel_map_art import W, H, Page, atlas, detail
from noel_score import DIR

TITLES = {'pc':'星灯雪镇 · 电脑地图','phone':'星灯雪镇 · 手机地图'}
DETAIL = {'pc':'星灯雪镇 · 电脑详图 · ','phone':'星灯雪镇 · 手机详图 · '}
TEX = 'textures/mzc_atlas/'
UI = 'ui/server_form.json'
GUIDE = 'scripts/atlas.js'


def itineraries(data, halls):
    stops=[]
    for name,x,z,idx,_,pos in data['places']:
        stop = ('' if len(stops)<9 else '南门钟楼' if name=='南门车站' else name)
        hall = halls[idx]
        assert (next(t for t in hall[5] if t[0]==stop) if stop else hall[4])[1]==pos
        stops.append([name,idx,stop])
    for plot in data['plots']:
        name=plot['name']
        assert (halls[9][4] if name=='筑梦庭院' else halls[9][5][0])[1]==plot['gate']
        stops.append([name,9,'' if name=='筑梦庭院' else name])

    # Separate the station, dome, theatre and densely packed upper floors.
    # Each card contains at most six labelled landings.
    pages=[]
    def add(idx, part, centre, width, title=None):
        pages.append((title or halls[idx][0],idx,[(n,p) for n,p,_ in halls[idx][5][part]],centre,width))
    for i,(_,x,z,*_) in enumerate(data['places'][:9]):
        if i==6:
            add(i,slice(0,4),(-11,96),42)
            add(i,slice(4,9),(10,98),50,'旅舍东翼')
        elif i==8:
            add(i,slice(4),(-101,0),53)
            add(i,slice(4,8),(-96,1),53,'花窗礼堂')
        else:
            add(i,slice(0,4) if i==2 else slice(None),(x,z),111 if i==0 else 57)
    add(8,slice(8,None),(-137,0),77,'圣诞水晶球')
    add(6,slice(9,None),(12,146),54,'南门车站')
    add(2,slice(4,None),(0,-166),61,'雪幕剧场')
    add(9,slice(None),(384,-160),0,'东岭雪原')
    pages.append(('筑梦庭院',9,[halls[9][4][:2]],(384,0),0))
    assert {p[0] for p in stops} <= {p[0] for p in pages}
    assert sorted(n for _,_,sub,_,_ in pages for n,_ in sub)==sorted(
        [t[0] for h in halls for t in h[5]]+[halls[9][0]])
    return stops,pages


def geometry(rect):
    x,y,w,h=rect
    def pct(u,v):
        return [f'{100*u/W:.5f}%',f'{100*v/H:.5f}%']
    return dict(anchor_from='top_left',anchor_to='top_left',offset=pct(x,y),size=pct(w,h))


def visible(expr):
    return [{'binding_name':'#title_text'},
            dict(binding_type='view',source_property_name=expr,target_property_name='#visible')]


def button(i,rect):
    return {f'trip_{i}@server_form.mzc_travel':dict(collection_index=i,**geometry(rect))}


def targets(key,blocks,first=0):
    return {key:dict(type='collection_panel',layer=3,size=['100%','100%'],collection_name='form_buttons',
                     controls=[button(i,rect) for i,rect in enumerate(blocks,first)])}


def card(key,page,titles):
    controls=[{'sheet':dict(type='image',size=['100%','100%'],texture=TEX+key,layer=1)},
              targets('places',page.areas),
              {'close@server_form.mzc_hit':{'$pressed_button_name':'button.menu_exit',
                                          '$button_tts_name':'关闭',**geometry(page.close)}}]
    if hasattr(page,'pins'):
        controls.append(targets('points',page.pins,3))
    else:
        controls.append({'here':dict(type='label',text='#form_text',color=[.24,.16,.10],
                                    text_alignment='center',layer=2,**geometry(page.location))})
    expr='('+' or '.join(f"(#title_text = '{s}')" for s in titles)+')'
    return {key:dict(type='panel',size=['100%','100%'],controls=controls,bindings=visible(expr))}


def ui(cards):
    # Keep both vanilla factories intact. Only the two map titles and
    # their named detail pages opt into the alternate ActionForm renderer.
    def append(array,values):
        return {'modifications':[dict(array_name=array,operation='insert_back',value=values)]}
    normal=[f"(not (#title_text = '{v}'))" for v in TITLES.values()]
    normal.extend(f"((#title_text - '{prefix}') = #title_text)" for prefix in DETAIL.values())
    factory={'mzc_atlas_factory':dict(type='panel',size=['100%','100%'],factory={
        'name':'server_form_factory','control_ids':{'long_form':'@server_form.mzc_atlas'}})}
    hit=dict(layer=5,sound_volume=.55,controls=[
        {'default':{'type':'panel'}},
        *[{state:dict(type='image',size=['100%','100%'],texture=TEX+state)}
          for state in ('hover','pressed')]])
    travel={'$pressed_button_name':'button.form_button_click',
            '$button_bindings':[dict(binding_type='collection_details',binding_collection_name='form_buttons')]}
    # The stock main_screen_content is a zero-sized centre anchor. Expand
    # its coordinate space, leaving the native fixed-size dialogs centred.
    return {'namespace':'server_form',
            'main_screen_content':dict(size=['100%','100%'],**append('controls',[factory])),
            'long_form':append('bindings',visible('('+' and '.join(normal)+')')),
            'mzc_hit@common.button':hit,'mzc_travel@server_form.mzc_hit':travel,
            'mzc_atlas':dict(type='panel',layer=6,size=[f'{100*W/H:.5f}%y','94%'],
                             max_size=['96%',380],min_size=[288,160],
                             controls=[{'atlas_frame':dict(type='panel',size=['100%',f'{100*H/W:.5f}%x'],
                                                           controls=cards)}])}


def install_map(data,guide,score):
    meta,ground,plots=atlas()
    stops,pages=itineraries(meta,data['HALLS'])
    routes=[[title,[[n,i,'' if n=='筑梦庭院' else n] for n,_ in sites]]
            for title,i,sites,_,_ in pages]
    constants=dict(atlasStops=stops,atlasPages=routes,atlasTitles=TITLES,detailTitles=DETAIL)
    save(guide/GUIDE,''.join('export const '+k+'='+js(v)+';\n' for k,v in constants.items()))
    cards=[]
    folder=score/TEX
    folder.mkdir(exist_ok=True,parents=True)
    def register(key,page,titles):
        cards.append(card(key,page,titles))
        sheet=page.image
        if key not in TITLES:
            sheet=sheet.resize((1040,611),Image.Resampling.LANCZOS)
        sheet.quantize(256,dither=Image.Dither.NONE).convert('RGB').save(folder/(key+'.png'))
    for device,title in TITLES.items():
        register(device,Page(device=='phone').overview(meta,ground,plots),[title])
    for i,item in enumerate(pages):
        register(f'zoom_{i}',detail(ground,plots,item,i+1,len(pages)),[s+item[0] for s in DETAIL.values()])
    for key,tint in [('hover',(255,222,134,52)),('pressed',(82,47,26,100))]:
        im=Image.new('RGBA',(128,72))
        pen=ImageDraw.Draw(im)
        pen.rounded_rectangle((0,0,127,71),8,tint,'#fff2bb',4)
        im.save(folder/(key+'.png'))
    save(score/UI,js(ui(cards)))
    print('In-game atlas:',len(stops),'landmarks,',len(pages),'close-ups',flush=True)


def verify_map(z):
    score='resource_packs/score/'
    guide='behavior_packs/guide/'+GUIDE
    layout=json.loads(z.read(score+UI))
    cards=layout['mzc_atlas']['controls'][0]['atlas_frame']['controls']
    defs={line.split('=',1)[0].split()[-1]:json.loads(line.split('=',1)[1][:-1])
          for line in z.read(guide).decode().splitlines()}
    assert len(cards)==2+len(defs['atlasPages']) and len(defs['atlasStops'])==14
    files={guide,score+UI,score+TEX+'hover.png',score+TEX+'pressed.png'}
    for j,entry in enumerate(cards):
        (key,panel),=entry.items()
        controls=panel['controls']
        asset=score+controls[0]['sheet']['texture']+'.png'
        files.add(asset)
        with Image.open(BytesIO(z.read(asset))) as sheet:
            assert sheet.width*H==sheet.height*W
            sheet.verify()
        expected=19 if j<2 else 3+len(defs['atlasPages'][j-2][1])
        groups=[v for child in controls for v in child.values() if v.get('type')=='collection_panel']
        for g,group in enumerate(groups):
            rects=[]
            for i,child in enumerate(group['controls'],3 if g else 0):
                spec=next(iter(child.values()))
                assert i==spec['collection_index'] and i<expected
                x,y,w,h=[float(v[:-1]) for v in spec['offset']+spec['size']]
                assert 0<=x<x+w<=100 and 0<=y<y+h<=100,(key,i)
                assert all(x+w<=a or a+c<=x or y+h<=b or b+d<=y for a,b,c,d in rects),(key,i)
                rects.append((x,y,w,h))
            assert len(rects)==expected-(3 if g else 0)
    assert files<=set(z.namelist())
    return files
