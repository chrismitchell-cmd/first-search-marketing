"""Strategic Marketing Partnership page (/strategic-marketing-partnership/).
Same layout conventions as the service pages: light geometric hero, purple trust band, "Sound familiar?" problem cards,
then light and purple sections alternating, FAQ and the gradient CTA banner. Native Elementor widgets only, so every
word is editable. Framework stage names stay out of headlines."""
from comp import *
from pages_a import GEO

CTA = ('Book a strategy call', '/contact-us/')

SP = dict(
    title='Strategic Marketing Partnership | Marketing That Pays for Itself | First Search Marketing',
    h1=('Marketing that', 'pays for itself.'),
    lead='<b>Your marketing department, without the hiring.</b> We build the foundation, launch what brings in leads, then improve it '
         'every week, with one team across every channel and a guarantee in writing. You’ll always know what’s working.',
    pills=['$5,000/month · 6-month partnership', '$30K revenue guarantee', 'Limited to a few partners at a time'],
    trust=[('$30K', 'in revenue in 6 months, guaranteed'), ('6', 'months to build, launch and grow'), ('1', 'team running every channel')],
    pains=[('analytics.webp', 'You don’t know what’s working.',
            'You’re spending on marketing, but nobody can tell you which part brings in customers and which part just costs money.'),
           ('growth.webp', 'There’s no system or strategy.',
            'A post here, an ad there, a website that hasn’t changed in years. Nothing connects, so nothing builds on itself.'),
           ('trust.webp', 'You’ve been burned by agencies before.',
            'Big promises, vague reports and a contract you couldn’t wait to end. You’re not signing up for that again.')],
    guarantee=('$30K in 6 months,', 'or we work free until you get there.'),
    guarantee_text='If our work hasn’t generated at least $30,000 in revenue for your business within 6 months, we keep working for free until it does. '
                   'No fine print games: the requirements are written down and agreed before we start.',
    guarantee_points=['$5,000/month for a 6-month partnership', 'Revenue measured with you, every month', 'You own everything we build'],
    guarantee_fine='Guarantee subject to the written partnership requirements provided at signing, after an initial sales conversation. '
                   'Ad spend is separate from your fee and doesn’t count toward the guarantee.',
    phases=[('Month 1', 'Foundation', 'web.png', 'We set up everything your marketing runs on.', [
                '<b>Brand &amp; positioning workshop:</b> who you serve, why you win, and what you say',
                '<b>New website</b> built on that positioning, with CRM integration and conversion tracking',
                '<b>Owner dashboard:</b> see what’s working at a glance',
                '<b>Full local SEO setup:</b> Google Business Profile, citations, reviews and on-page optimization']),
            ('Month 2', 'Launch', 'advertising.webp', 'We switch on what brings in leads.', [
                '<b>Ads live:</b> audiences, creative, copy, video and campaign setup',
                '<b>Lead generation system:</b> lead magnet, landing page and automated email follow-up',
                '<b>Email marketing:</b> list cleanup, newsletter design and a content calendar',
                '<b>Social strategy:</b> audience research, content plan, and month 3 posts ready to go',
                '<b>Brand audit:</b> consistency across every channel, with fixes']),
            ('Months 3–6 · every month', 'Grow', 'growth.webp', 'We improve it every week.', [
                '<b>SEO:</b> weekly optimizations, a monthly audit, and 5+ new blogs, location or service pages',
                '<b>Ads:</b> fresh creative, active management and weekly optimization',
                '<b>Social:</b> 3+ posts per week, created and published',
                '<b>Email:</b> a bi-weekly newsletter',
                '<b>One new lead generator:</b> a quiz, checklist, guide or automation',
                '<b>One new brand asset:</b> a flyer, mailer, sales deck or internal doc',
                '<b>Monthly video report:</b> what’s working, what isn’t, and what we’re changing next'])],
    month7=[('handshake.webp', 'Keep what worked.', 'The channels, campaigns and content that brought in customers stay, and get more of the budget.'),
            ('analytics.webp', 'Cut what didn’t.', 'Six months of data tells us what to stop. No sunk-cost thinking, no “let’s give it another month.”'),
            ('growth.webp', 'Run the next 6 months on what we learned.', 'A new plan built on your real numbers, not guesses, so the second six months start ahead of the first.')],
    faq=[('Who pays for ad spend?',
          'You do, directly to the ad platforms (Google, Meta or LinkedIn). Ad spend is separate from your $5,000/month fee, and it doesn’t count toward the $30K guarantee. '
          'We manage and optimize it; you always see exactly what’s spent.'),
         ('What do we own at the end?',
          'Everything. Once the partnership is paid in full, the website, ad accounts, CRM and content are yours. Nothing is held hostage if you ever move on.'),
         ('Can any business sign up?',
          'No. We take on only a few partnerships at a time so every partner gets our full team. Partnerships are offered after a strategy call, once we’re both '
          'confident we can hit the guarantee for your business.'),
         ('What happens on the strategy call?',
          'We learn about your business, your goals and what you’ve tried so far, look at where your marketing stands today, and tell you honestly whether this '
          'partnership is the right fit. If it isn’t, we’ll point you to what is.'),
         ('How does the $30K guarantee work?',
          'If our work hasn’t generated at least $30,000 in revenue for your business within 6 months, we keep working for free until it does. The requirements '
          'that apply are put in writing and provided at signing, after an initial sales conversation, so you know exactly how it’s measured.'),
         ('What does the $5,000/month include?',
          'Everything on this page: the month 1 foundation, the month 2 launch, and every monthly deliverable from month 3 to 6, plus the reporting. The only '
          'separate cost is your ad spend.'),
         ('What happens after six months?',
          'We keep what worked, cut what didn’t, and plan the next six months on what we learned. Your results and your numbers decide what comes next.')],
    final=('Ready for marketing that pays for itself?', 'Limited to a few partners at a time. Let’s see if you’re a fit.'),
)

def _phase(label, name, icon, sub, items, hl=False):
    kids = [image(f'assets/img/icons/{icon}', 'fs-sp-icon', 56, alt=''), heading(label, 'p', 'fs-eyebrow'), heading(name, 'h3'),
            text(f'<p>{sub}</p>', 'fs-sp-sub'), icon_list(items, 'fas fa-check', 'fs-checks fs-sp-list')]
    return con(*kids, cls='fs-sp-phase ' + ('fs-purple-card fs-dark fs-sp-phase--grow' if hl else 'fs-gcard'), gap_=10, p=pad(30, 28, 32, 28),
               s={'width': PCT(31), 'width_tablet': PCT(100), 'width_mobile': PCT(100)})

def partnership():
    s = SP
    hero_sec = hero('Strategic Marketing Partnership', f'{s["h1"][0]} <span class="fs-gt">{s["h1"][1]}</span>', s['lead'], cta=CTA,
                    link=('See what’s included', '#included'),
                    media=con(image('assets/img/design/team-group.webp', 'fs-sp-hero-img', '100%', alt='The First Search Marketing team'),
                              cls='fs-sp-hero-media', p=pad(0), s={'width': PCT(44), 'width_mobile': PCT(100)}),
                    extra=[icon_list(s['pills'], 'fas fa-check', 'fs-check-pills fs-sp-pills')])
    pains = problem('Sound familiar?', 'Marketing shouldn’t feel like <span class="fs-gt">a guessing game.</span>',
                    s['pains'], 'You need a marketing department. <span class="fs-sky">Not another vendor.</span>', numbered=True)
    pains['settings']['css_classes'] += ' fs-sp-problem'
    g = section(row(col(image('assets/img/design/guarantee-seal.webp', 'fs-sp-seal', 220, 'center', alt='FirstSearch Guarantee: results in writing'),
                        wpct=28, align='center', justify='center'),
                    col(eyebrow('Our guarantee'), heading(f'{s["guarantee"][0]}<br><span class="fs-gt">{s["guarantee"][1]}</span>', 'h2'),
                        text(f'<p>{s["guarantee_text"]}</p>', 'fs-lead'), icon_list(s['guarantee_points'], 'fas fa-check', 'fs-check-pills fs-sp-gpoints'),
                        text(f'<p>{s["guarantee_fine"]}</p>', 'fs-sp-fine'), wpct=66, gap_=18),
                    gap_=48, align='center', s={'flex_direction_mobile': 'column'}),
                cls='fs-dark fs-sp-guarantee', title='Guarantee')
    phases = [_phase(*ph, hl=(i == 2)) for i, ph in enumerate(s['phases'])]
    timeline = section(sec_head('What’s included', 'Your first <span class="fs-gt">six months.</span>',
                                'Build the foundation, launch what brings in leads, then improve it every week. Here’s exactly what happens, and when.'),
                       row(*phases, gap_=28, align='stretch', wrap=True, cls='fs-sp-phases fs-nostyle'),
                       button(*CTA, 'fs-btn-lg', 'center'),
                       cls='fs-geo fs-sp-timeline', title='Timeline', bg_img=GEO, gap_=40)
    timeline['settings']['_element_id'] = 'included'
    m7cards = [con(image(f'assets/img/icons/{i}', 'fs-sp-icon', 52, alt=''), heading(t, 'h3'), text(f'<p>{d}</p>'), cls='fs-gcard fs-sp-m7card', gap_=10, p=pad(28),
                   s={'width': PCT(31), 'width_mobile': PCT(100)}) for i, t, d in s['month7']]
    month7 = section(sec_head('Month 7 and beyond', 'Then we do it again, <span class="fs-gt">smarter.</span>',
                              'After six months you have a working system and real numbers. Here’s how we use them.'),
                     row(*m7cards, gap_=28, align='stretch', wrap=True, cls='fs-nostyle'), cls='fs-dark fs-sp-m7', title='Month 7 and beyond', gap_=40)
    return [hero_sec,
            trust(s['trust']),
            pains,
            g,
            timeline,
            month7,
            faq('Partnership <span class="fs-gt">questions</span>', s['faq']),
            cta_banner(s['final'][0], s['final'][1], CTA[0], CTA[1])]
