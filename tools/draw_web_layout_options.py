#!/usr/bin/env python3
"""Draw two schematic web UI proposals for discussion."""
from html import escape
from pathlib import Path

parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="660" viewBox="0 0 1120 660" role="img" aria-label="Два варианта интерфейса веб-конвертера">']
def rect(x,y,w,h,fill,stroke="none",r=12):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')
def text(x,y,value,size=14,color="#26334b",weight=400):
    parts.append(f'<text x="{x}" y="{y}" font-family="system-ui,Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(value)}</text>')
rect(0,0,1120,660,"#eef1f7",r=0)
text(28,38,"Варианты интерфейса Web",24,weight=700)
text(28,62,"Схемы для обсуждения · элементы показаны условно",14,"#58657a")
for x,title in [(24,"A · Рабочая область"),(568,"B · Пошаговый режим")]:
    rect(x,82,528,552,"#ffffff","#c9d1e0",18)
    text(x+18,112,title,19,weight=700)
    rect(x+14,128,500,40,"#26334b",r=8)
    text(x+26,153,"EInkXT  /  Book Converter",15,"#ffffff",600)
# A
x=24
rect(x+14,180,302,132,"#f2f0ff","#b9b2f6")
text(x+28,204,"Добавить книги",16,weight=700)
text(x+28,226,"Перетащите файлы сюда",13,"#58657a")
rect(x+28,244,126,40,"#5144c7",r=8);text(x+42,269,"Выбрать файлы",13,"#ffffff",600)
rect(x+164,244,132,40,"#ffffff","#b9b2f6",8);text(x+178,269,"Папка",13,weight=600)
rect(x+14,322,302,210,"#f7f8fb","#d3d9e5")
text(x+28,347,"Очередь · 2 книги",16,weight=700)
for y,n in [(361,"Роман.fb2.zip"),(422,"Сборник.epub")]:
    rect(x+26,y,278,52,"#ffffff","#d3d9e5",8);text(x+36,y+23,n,13,weight=600);text(x+36,y+41,"Готово",11,"#497357")
rect(x+326,180,188,352,"#f7f8fb","#d3d9e5")
text(x+338,205,"Параметры",15,weight=700)
for y,label in [(225,"Выход: EPUB 3"),(287,"Профиль: X4"),(349,"Изображения")]:
    rect(x+338,y,164,50,"#ffffff","#d3d9e5",8);text(x+347,y+29,label,12)
rect(x+14,546,500,48,"#5144c7",r=10);text(x+166,576,"Конвертировать · 2",16,"#ffffff",700)
text(x+18,619,"Для регулярных пакетных задач",13,"#58657a")
# B
x=568
rect(x+14,180,500,44,"#f2f0ff",r=8)
text(x+28,207,"1  Книги       2  Параметры       3  Результат",14,"#5144c7",600)
rect(x+14,236,500,296,"#f7f8fb","#d3d9e5")
text(x+32,269,"Выберите исходные книги",17,weight=700)
rect(x+32,286,464,112,"#ffffff","#b9b2f6")
text(x+143,328,"Перетащите файлы",15,weight=600)
text(x+134,354,"или откройте папку",13,"#58657a")
text(x+32,432,"Добавлено 2 книги",15,weight=600)
text(x+32,457,"Роман.fb2.zip  ·  Сборник.epub",13,"#58657a")
rect(x+14,546,500,48,"#5144c7",r=10);text(x+180,576,"Далее",16,"#ffffff",700)
text(x+18,619,"Для первого знакомства с конвертером",13,"#58657a")
parts.append('</svg>')
Path("docs/web-layout-options.svg").write_text("\n".join(parts), encoding="utf-8")
