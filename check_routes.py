from backend.app import create_app
app = create_app()
rules = list(app.url_map.iter_rules())
print(len(rules), 'routes')
for r in sorted(rules, key=lambda x: x.rule):
    print(' ', r.rule)
