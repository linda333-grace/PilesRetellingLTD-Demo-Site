import json
d = json.load(open('project_data.json'))
t = d['tasks']
for x in t:
    if x['id'] == 1:
        x['wbs'] = '1.0'
        print(f'Updated ID 1 WBS to "1.0"')
        break
with open('project_data.json', 'w', encoding='utf-8') as f:
    json.dump(d, f, indent=1)
print('Saved project_data.json')