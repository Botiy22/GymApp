"""Security: text from users (own data, friends, posts, shared routines, AI replies, imported files) must show as text.
A hostile value is planted everywhere it can come from, then many screens are opened. The test fails if the payload
turns into real page elements, runs script, or trips the content security policy. All data is local fixtures."""
import json
import os
import random
import unittest
import test_responsive_polish as responsive

P = '"><img id=pwn src=x onerror="window.__pwn=1"><b id=pwn2>x</b><a id=pwn3 href="javascript:window.__pwn=2">'
PNG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
FRIEND = {'user_id': 'f1', 'username': 'friend_one', 'display_name': P, 'avatar': PNG, 'theme': 'mint'}
CHECK = """()=>{const bad=[...document.querySelectorAll('#pwn,#pwn2,#pwn3,[onerror],a[href^="javascript:"],img[src^="x"]')].map(e=>e.outerHTML.slice(0,80));
 return {bad, ran: window.__pwn||0, csp: window.__csp||[]};}"""


class SecurityInjection(unittest.TestCase):
    setUpClass = classmethod(responsive.ResponsivePolish.setUpClass.__func__)
    tearDownClass = classmethod(responsive.ResponsivePolish.tearDownClass.__func__)

    def social_page(self):
        ctx = self.browser.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', reduced_motion='reduce'); self.addCleanup(ctx.close)
        ctx.route('**/js/config.js', lambda r: r.fulfill(body="window.CLOUD={url:'https://fixture.supabase.co',key:'fixture-public-key-long-enough'}", content_type='application/javascript'))
        ctx.add_init_script("localStorage.setItem('gymapp.v1.session',JSON.stringify({access_token:'fixture-token',expires_at:4000000000,user:{id:'owner',email:'owner@example.test'}}));"
                            "window.__csp=[];document.addEventListener('securitypolicyviolation',e=>window.__csp.push(e.violatedDirective+' '+e.blockedURI));")
        snapshot = {'version': 1, 'routine': {'name': P, 'icon': 'push', 'items': [{'ex': 'Barbell_Squat', 'label': P, 'sets': 3, 'reps': P[:20], 'rest': 90}]},
                    'myEx': []}
        post = {'id': 'p1', 'owner': 'f1', 'kind': 'post', 'caption': P, 'created_at': '2026-11-20T10:00:00Z', 'likes': 1, 'liked': False, 'thumb': PNG, 'image': PNG}
        story = {**post, 'id': 's1', 'kind': 'story', 'expires_at': '2099-01-01T00:00:00Z'}
        answers = {
            'social_dashboard_v2': {'competition_version': 2, 'profile': {'username': 'owner', 'display_name': P, 'bio': P, 'stats': {'score': 5}},
                                    'incoming': [{'id': 'r1', **FRIEND, 'username': 'asker'}], 'outgoing': [{'id': 'r2', **FRIEND, 'username': 'waiting'}],
                                    'friends': [FRIEND], 'leaderboard': [{**FRIEND, 'score': 9}, {'user_id': 'owner', 'username': 'owner', 'display_name': P, 'score': 5}]},
            'social_view_profile': {**FRIEND, 'bio': P, 'cover_photo': PNG, 'cover_style': 'photo', 'badges': [P], 'stats': {'score': 9}},
            'social_profile_activity': {'likes': 1, 'liked': False, 'reviews': [{'id': 'rv', 'author': 'f1', 'username': 'friend_one', 'rating': 5, 'body': P}],
                                        'routines': [{'id': 'sr', 'source_id': 'x', 'snapshot': snapshot}]},
            'social_routine_get': snapshot,
            'social_post_feed': {'posts': [post], 'authors': {'f1': FRIEND}},
            'social_story_feed': [{'user': FRIEND, 'own': False, 'friend': True, 'latest': post['created_at'], 'items': [story]}],
            'social_user_media': {'user': FRIEND, 'own': False, 'friend': True, 'post_count': 1, 'posts': [post], 'stories': [story],
                                  'highlights': [{'id': 'h1', 'name': P[:30], 'cover': PNG, 'items': [story]}]},
            'social_media': [post], 'social_post_likers': [FRIEND], 'social_story_archive': [story],
            'social_contact_settings': {'email': False, 'phone': False},
        }
        def api(route):
            name = route.request.url.split('?')[0].rstrip('/').split('/')[-1]
            route.fulfill(json=answers.get(name, []))
        ctx.route('https://fixture.supabase.co/**', api)
        page = ctx.new_page(); errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
        page._dismiss = lambda d: d.dismiss(); page.on('dialog', page._dismiss)
        page.goto(f'http://127.0.0.1:{self.server.server_port}/'); page.wait_for_function('()=>!!window.__gym')
        page.evaluate('(P)=>{const d=Store.d;d.settings.lang="en";d.settings.calm=true;d.onboarded=true;'
                      'd.routines.push({id:"evil",name:P,items:[{ex:"Barbell_Squat",sets:3,reps:"8",rest:90,note:P}]});'
                      'd.myEx=[{id:"my_evil",n:P,p:["chest"],s:[],eq:"other",steps:[P]}];'
                      'd.myFoods=[{id:"mf",name:P,kcal:100,p:1,c:1,f:1,aliases:[P]}];'
                      'const day=new Date().toISOString().slice(0,10);d.food[day]=[{id:"fd",name:P,kcal:100,p:1,c:1,f:1,g:100,note:P}];'
                      'd.workouts.push({id:"w1",rid:"evil",name:P,start:Date.now()-3600e3,end:Date.now(),entries:[{ex:"Barbell_Squat",sets:[{kg:50,reps:5,note:P}]}]});'
                      'd.chats=[{id:"c1",t:Date.now(),msgs:[{role:"user",content:P},{role:"assistant",content:"**"+P+"**\\n# "+P}]}];'
                      'd.settings.publicProfile={username:"owner",displayName:P,bio:P};Store.save();__gym.render()}', P)
        return page, errors

    def assert_clean(self, page, where):
        r = page.evaluate(CHECK)
        self.assertEqual(r['bad'], [], f'markup injected at {where}')
        self.assertEqual(r['ran'], 0, f'script ran at {where}')
        self.assertEqual([c for c in r['csp'] if 'script' in c], [], f'script blocked by CSP at {where} (escaping failed)')

    def test_hostile_text_stays_text_everywhere(self):
        page, errors = self.social_page()
        rnd = random.Random(7); steps = 0
        skip = r'^(pdf-plan|data-reset|reset|wipe|export|import|backup|restore|install|update-app|sign|auth|gate|photo|cam|scan|file|ride-start|lang|link|open-url|del-account|logout|cloud|post-delete|routine-remove|w-delete)'
        for _ in range(int(os.environ.get('SEC_STEPS', '450'))):
            action = page.evaluate("""([r,skip])=>{const dlg=[...document.querySelectorAll('dialog[open]')].pop();const scope=dlg||document;
              const els=[...scope.querySelectorAll('[data-a],#tabbar [data-tab],[data-sw]')].filter(e=>!e.disabled&&e.getClientRects().length&&!new RegExp(skip).test(e.dataset.a||''));
              if(!els.length||(dlg&&r>.9)){dlg?dlg.close():0;return 'close';}
              const e=els[Math.floor(r*1e6)%els.length];e.click();return (e.dataset.a||e.dataset.tab||e.dataset.sw);}""", [rnd.random(), skip])
            page.wait_for_timeout(30); steps += 1
            if steps % 15 == 0: self.assert_clean(page, f'step {steps} after {action}')
        for tab in ['home', 'food', 'goals', 'settings']:
            page.evaluate('(t)=>{document.querySelectorAll("dialog[open]").forEach(d=>d.close());document.querySelector(`#tabbar [data-tab=${t}]`).click()}', tab)
            self.assert_clean(page, 'tab ' + tab)
        page.locator('.profile-shortcut').click(); page.wait_for_timeout(300); self.assert_clean(page, 'profile')
        self.assertIn(P[:10], page.evaluate('document.body.innerText+[...document.querySelectorAll("dialog")].map(d=>d.innerText).join("")'), 'the hostile text is shown, as plain text')
        self.assertEqual([e for e in errors if 'pwn' in e], [])

    def test_imported_backup_with_hostile_text_and_oversize_file(self):
        page, errors = self.social_page()
        page.remove_listener('dialog', page._dismiss); page.on('dialog', lambda d: d.accept())
        doc = page.evaluate('Store.exportJSON()'); data = json.loads(doc)['data']; wrapped = {'app': 'gymapp', 'data': data}
        data['routines'].append({'id': 'imp', 'name': P, 'items': [{'ex': P, 'sets': 3, 'reps': '8', 'rest': 90}]})
        path = '/tmp/reppsy-hostile-backup.json'; open(path, 'w').write(json.dumps(wrapped))
        page.locator('#tabbar [data-tab=settings]').click()
        page.locator('input[data-in=import]').set_input_files(path); page.wait_for_timeout(400)
        page.wait_for_function('()=>Store.d.routines.some(r=>r.id==="imp")')
        page.evaluate("()=>{__gym.ui.tab='home';__gym.ui.workout='plans';__gym.render()}")
        self.assert_clean(page, 'after import')
        big = '/tmp/reppsy-huge-backup.json'
        with open(big, 'w') as f: f.write('{"app":"gymapp","pad":"' + 'a' * (26 * 1024 * 1024) + '"}')
        before = page.evaluate('JSON.stringify(Store.d).length')
        page.locator('#tabbar [data-tab=settings]').click(); page.locator('input[data-in=import]').set_input_files(big); page.wait_for_timeout(500)
        self.assertEqual(before, page.evaluate('JSON.stringify(Store.d).length'), 'an oversized file is refused')
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()
