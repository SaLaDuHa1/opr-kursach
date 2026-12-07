# -*- coding: utf-8 -*-
import docx

P = r'C:\Users\user\Desktop\www\OPR_Kursach\report\Курсач ОПР (Ластовые правки полсе ОК) — итог.docx'
d = docx.Document(P)
changed = 0
for p in d.paragraphs:
    if p.text.startswith('Курсовой проект:'):
        runs = p.runs
        if not runs:
            continue
        text = p.text.replace('40 с.', '49 с.')
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
        changed += 1
        print('updated:', text)
d.save(P)
print('changed', changed)
