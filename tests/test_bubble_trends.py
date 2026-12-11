import unittest
import test_responsive_polish as responsive

SEED = '''()=>{const d=Store.d,day=n=>{const x=new Date();x.setDate(x.getDate()-n);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')};
d.settings.targets={kcal:2000,p:150,c:220,f:70};d.settings.weekGoal=4;
const F=(kcal,p)=>({id:'f'+Math.random(),name:'Meal',g:100,kcal,p,c:10,f:5,t:Date.now()});
d.food={};d.food[day(0)]=[F(500,30)];d.food[day(1)]=[F(1600,100)];d.food[day(2)]=[F(1800,120)];d.food[day(4)]=[F(1400,80)];d.food[day(40)]=[F(1000,50)];
const s=new Date();s.setHours(9,0,0,0);d.workouts=[{id:'w1',name:'Push',start:s.getTime(),end:s.getTime()+3600e3,entries:[{ex:'Pushups',sets:[{kg:0,reps:10},{kg:0,reps:10},{kg:0,reps:8}]}]}];
Store.save();__gym.render()}'''


class BubbleTrends(unittest.TestCase):
    """2.63: today's summary as a big number with macro bubbles, and day-column diagrams with a dashed goal line."""
    setUpClass = classmethod(responsive.ResponsivePolish.setUpClass.__func__)
    tearDownClass = classmethod(responsive.ResponsivePolish.tearDownClass.__func__)
    page = responsive.ResponsivePolish.page
    bounds = responsive.ResponsivePolish.bounds

    def test_food_summary_week_average_and_trends_sheet(self):
        for width, lang in [(320, 'hu'), (390, 'en')]:
            p, errors = self.page(width, 844, lang, 16)
            p.evaluate(SEED)
            p.locator('#tabbar [data-tab=food]').click()
            self.assertEqual(p.locator('[data-calorie-total]').inner_text(), '500')
            self.assertEqual(p.locator('.macro-bubble').count(), 3)
            self.assertEqual(p.locator('.bubble-day .dial-wrap').count(), 1)   # the calorie clock stays on the food page
            if lang == 'en':
                self.assertEqual(p.locator('.calorie-remaining').inner_text(), '1,500 kcal remaining')
                self.assertIn('120 left of 150', p.locator('.macro-bubble.mb-p').inner_text())
            # The 7-day average counts only logged days and leaves today out: (1600+1800+1400)/3 = 1600
            card = p.locator('.trend-card')
            self.assertIn('1' + (',' if lang == 'en' else '') + '600', card.inner_text().replace(' ', '').replace(' ', ''))
            self.assertEqual(card.locator('.col').count(), 7)
            self.assertEqual(card.locator('.col.empty').count(), 3)
            self.assertEqual(card.locator('.col.today').count(), 1)
            self.assertEqual(card.locator('.col-goal').count(), 1)
            card.click()
            sheet = p.locator('#sheet')
            self.assertEqual(sheet.locator('.trend-chart .col').count(), 7)
            self.assertEqual(sheet.locator('.trend-chart .col-v').count(), 4)
            if lang == 'en':
                self.assertIn('3 of 6 days logged. Today isn’t counted yet.', sheet.locator('.trend-summary').inner_text())
                self.assertIn('100', sheet.locator('.trend-mid').inner_text())
            sheet.locator('[data-a=trend-len][data-n="30"]').click()
            self.assertEqual(sheet.locator('.trend-chart .col').count(), 30)
            self.assertEqual(sheet.locator('.trend-chart .col-v').count(), 0)
            sheet.locator('[data-a=trend-shift][data-d="1"]').click()
            self.assertEqual(sheet.locator('.trend-chart .col.today').count(), 0)
            self.assertEqual(sheet.locator('.trend-chart .col:not(.empty)').count(), 1)  # the day 40 days ago
            self.assertTrue(sheet.locator('[data-a=trend-shift][data-d="-1"]').is_enabled())
            sheet.locator('[data-a=trend-len][data-n="90"]').click()
            self.assertEqual(sheet.locator('.trend-chart .col').count(), 90)
            self.bounds(p, 'trends sheet')
            p.locator('[data-a=sheet-close]').click()
            self.assertEqual(errors, [])

    def test_training_week_columns(self):
        p, errors = self.page(390, 844, 'en', 16)
        p.evaluate(SEED)
        p.evaluate('()=>{__gym.ui.tab="home";__gym.ui.workout="train";__gym.render()}')
        week = p.locator('.week-bubble')
        self.assertIn('1 / 4', week.locator('.trend-head').inner_text())
        self.assertEqual(week.locator('.col').count(), 7)
        self.assertEqual(week.locator('.col.today .col-v').inner_text(), '3')
        self.bounds(p, 'training week')
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()
