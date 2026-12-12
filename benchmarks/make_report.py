#!/usr/bin/env python3
"""Render an optional Russian-language PDF from verified runner results."""
from collections import Counter
import argparse, hashlib, json, zipfile
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

NAVY='#132338'; TEAL='#0b6c66'; MUTE='#485c70'; GREY='#dfe6ee'
CYAN='#ecf7f6'; PAPER='#f6f8fb'; RED='#9c4832'
PART={'known-night-trio':'Известное трио','prior-corpus':'Предыдущий корпус',
      'fresh-public':'Новые открытые модели','synthetic-controls':'Контрольные модели'}
REASON={'single_volume_required':'Не единый замкнутый объём',
        'color_threshold':'Ниже порога цвета','repair_not_single_solid':'Ремонт не дал единого объёма',
        'shape_error_threshold':'Ремонт слишком меняет форму','no_assemblable_cut':'Сборный разрез не найден',
        'repair_grid_limit':'Сетка ремонта слишком велика','monochrome_source':'Модель монохромная',
        'no_source_colors':'Нет цветов в исходнике'}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('results',type=Path);a.add_argument('pdf',type=Path)
    a.add_argument('--bambu-02',type=Path,help='Optional independently-run slicer JSON; STL SHA-256 must match')
    opt=a.parse_args()
    j=json.loads(opt.results.read_text())
    rows=j['results']; groups=list(PART)
    first=[r for r in rows if r['mode']=='strict']
    second={r['filename']:r for r in rows if r['mode']=='repair-lossy'}
    strict={r['filename']:r for r in first if r['status']=='exported'}
    relaxed={n:r for n,r in second.items() if r['status']=='exported'}
    b=j.get('bambu_slices',[])
    secondary=[]
    if opt.bambu_02:
        secondary=json.loads(opt.bambu_02.read_text())
        model=strict['control__stacked-two.glb']
        with zipfile.ZipFile(opt.results.parent/model['bundle']) as z:
            for rec in secondary:
                sha=hashlib.sha256(z.read(f"print/{rec['part']}.stl")).hexdigest()
                if sha!=rec['stl_sha256']:raise ValueError('Additional 0.2 mm run does not match benchmark STL')
        if len(secondary)!=2 or not all(x['generated_gcode'] and x['return_code']==0 and x['nozzle_mm']==.2 for x in secondary):
            raise ValueError('Additional 0.2 mm slicer results not fully verified')
    pdfmetrics.registerFont(TTFont('D','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    pdfmetrics.registerFont(TTFont('DB','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
    c=Canvas(str(opt.pdf),pagesize=A4);W,H=A4
    c.setTitle('ColorSplit-3D — результаты программных испытаний')
    def ink(x):c.setFillColor(colors.HexColor(x))
    def t(s,x,y,fs=10,col=NAVY,bold=False):
        ink(col);c.setFont('DB' if bold else 'D',fs);c.drawString(x,y,str(s))
    def box(x,y,w,h,fill):
        ink(fill);c.roundRect(x,y,w,h,8,stroke=0,fill=1)
    def footer(page):
        c.setStrokeColor(colors.HexColor(GREY));c.line(42,43,W-42,43)
        t('ColorSplit-3D  /  цифровые испытания, не физическая печать',42,27,8,MUTE)
        t(page,W-62,27,8,MUTE)
    def split_words(s,width,sz):
        acc=[];line=''
        for word in s.split():
            test=(line+' '+word).strip()
            if pdfmetrics.stringWidth(test,'D',sz)>width and line:
                acc.append(line);line=word
            else:line=test
        if line:acc.append(line)
        return acc
    def para(s,x,y,width=505,sz=10):
        for line in split_words(s,width,sz):
            t(line,x,y,sz,MUTE);y-=sz+5
        return y
    def title(head,sub,page):
        t('COLOR SPLIT / BENCHMARK',42,H-62,9,TEAL,True)
        t(head,42,H-101,24,NAVY,True)
        t(sub,42,H-124,9,MUTE)
        footer(page)
    ref_file=opt.results.parent/'git-sha.txt'
    ref=ref_file.read_text().strip()[:12] if ref_file.is_file() else 'зафиксированный снимок'
    title('Что получилось', f'Подготовка к одноцветным заданиям Bambu Lab A1 / {ref}.',1)
    intended=[r for r in first if r['partition']!='synthetic-controls']
    control=[r for r in first if r['partition']=='synthetic-controls']
    exported_names=set(strict)|set(relaxed)
    tally=lambda xs:f"{sum(r['filename'] in exported_names for r in xs)}/{len(xs)}"
    cards=((tally(intended),'публичных моделей'),(tally(control),'контрольных моделей'),
           (f"{sum(x['result']=='sliced' for x in b)}/{len(b)}" if b else '—','STL нарезано'))
    for i,(v,label) in enumerate(cards):
        x=42+i*172;box(x,H-221,163,74,CYAN if i==1 else PAPER);t(v,x+13,H-185,28,TEAL if i==1 else NAVY,True);t(label,x+13,H-204,9.5,MUTE)
    y=H-258;t('Разбивка по наборам',42,y,14,NAVY,True)
    y-=24
    for part in groups:
        a1=[x for x in first if x['partition']==part]; n=len(a1)
        if not n:continue
        ok=sum(x['filename'] in strict for x in a1); loose=sum(x['filename'] in relaxed for x in a1)
        t(PART[part],42,y,10)
        t(f'{n} шт.   |   {ok} строгих   |   {loose} дополнительных',283,y,9,TEAL,True);y-=28
    y-=7
    t('Bambu Studio, профиль A1',42,y,14,NAVY,True);y-=23
    if b:
        n=sum(r['result']=='sliced' for r in b);part_models=len({r['filename'] for r in b})
        sec=round(sum(x.get('estimate_seconds') or 0 for x in b if x['result']=='sliced'))
        wt=sum(x.get('estimated_grams') or 0 for x in b if x['result']=='sliced')
        y=para(f'Сопло 0,4 мм: нарезано {n} из {len(b)} STL ({part_models} модель): по одному цвету на задание. Оценка слайсера: {sec//60} мин {sec%60} с и {wt:.2f} г на успешные детали. G-code не подтверждает посадку штифтов, прочность или качество отпечатка.',42,y);y-=16
    else:
        y=para('В этом прогоне физическую печать и слайсерную выборку не запускали.',42,y);y-=16
    if secondary:
        secs=round(sum(x['time_seconds'] for x in secondary));hh,rem=divmod(secs,3600)
        wt=sum(x['grams'] for x in secondary)
        y=para(f'Сопло 0,2 мм: те же 2/2 STL (SHA совпали), {hh} ч {rem//60} мин и {wt:.2f} г. Оба прогона без замечаний слайсера.',42,y);y-=12
    t('Что означает результат',42,y,14,NAVY,True);y-=23
    cfg=j['configuration']
    y=para(f'Масштаб {cfg["size_mm"]:g} мм; палитра проверялась с лимитом {cfg["colors"]} цвета. Строгий порог 95%; отдельный режим допускает ремонт сетки и порог 55%. Это доля согласия по цифровой метрике, не точность реального цвета и не процент успешных отпечатков.',42,y);y-=12
    y=para('Публичные модели — аналоги. Геометрия Valve Deadlock и оригинальные фигурки Funko не использовались. Известное трио и предыдущий корпус не считаются независимой слепой выборкой. Контрольные модели отражают только заданные шаблоны.',42,y);y-=12
    before=[]
    for r in rows:
        err=r.get('report',{}).get('shape_p95_mm')
        if r['partition']=='known-night-trio' and r['mode']=='repair-lossy' and isinstance(err,(int,float)):
            before.append(err)
    if before:
        y=para(f'У известного трио ремонт отклонён до оценки цвета: смещение поверхности p95 было {min(before):.2f}–{max(before):.2f} мм при пределе 1,50 мм.',42,y);y-=12
    y=para('Источники и лицензии: benchmarks/inputs.csv. Строки всех запусков: results.csv; сырые отчёты, геометрические критерии, время и память: results.json.',42,y)
    c.showPage()
    def val(r):
        if r is None:return '—'
        raw=r.get('color_score');best=r.get('best_raw_score')
        if r['status']=='exported':return f'Экспорт {100*raw:.1f}%' if raw is not None else 'Экспорт'
        key=r.get('reason') or r['status']
        if not isinstance(key,str):key=r['status']
        s=REASON.get(key,key)
        if best is not None:s+=f' • {100*best:.1f}%'
        return s[:43]
    ordered=sorted(first,key=lambda r:(groups.index(r['partition']),r['filename']))
    for k in range(0,len(ordered),17):
        page=2+k//17
        title('По каждому исходнику', 'Строгий режим и отдельный повтор с ремонтом и потерями.',page)
        x1,x2,x3=42,220,380
        y=H-159
        t('Модель / набор',x1,y,9,TEAL,True);t('Строгий прогон',x2,y,9,TEAL,True);t('Ремонт / потери',x3,y,9,TEAL,True)
        y-=20
        for i,r in enumerate(ordered[k:k+17]):
            fn=r['filename'];name=Path(fn).stem.split('__')[-1]
            if i%2==0:box(37,y-15,W-74,33,PAPER)
            t(name,x1,y,9.5,NAVY,True);t(PART[r['partition']],x1,y-12,7,MUTE)
            s2=second.get(fn)
            for x,result in ((x2,r),(x3,s2)):
                v=val(result)
                lines=split_words(v,155,8)
                for q,line in enumerate(lines[:2]):t(line,x,y-(q*11),8,TEAL if result and result['status']=='exported' else MUTE)
            y-=35
        c.showPage()
    c.save()

if __name__=='__main__':main()
