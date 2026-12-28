"""Small line drawings for the exercises and the analysis: art/small.js, made from this file.

    python3 tools/small.py             # writes art/small.js again (needs nothing)
    python3 tools/small.py sheet.html  # and a page with all of them, on the three colours of the cards, to look at

A drawing is 160 x 130 units, the ground is at about 116. It takes its colours from the card it stands on:
--ln the lines, --pf the paper inside them, --sn the one lemon thing that every drawing has, --dim how strong a light is.
P paper, L line (T thin), B paper with its line, S lemon disc, Y another lemon shape, F filled with the colour of the lines.
OF says which exercise has which drawing (two exercises of one plan may share one). An exercise without a line in it gets `leaves`. `slip` is for the page of payment.
They belong to the same hand as the people (tools/people.py): plain lines, round ends, few details, one lemon thing.

SCENE holds the two wide pictures of the page of payment, 354 x 200 units: Damavand for people in Iran, the globe for everybody else. The same sun
stands at the same place in both, so that it seems to stay while the cards change. Their colours are --m1 (mountain, globe), --m2 (the ground in front),
--m3 (hills far away), --m4 (trees); what moves has a class of its own (sn, fly).
"""
import json, math, os, sys

def P(d): return f'<path fill="var(--pf)" stroke="none" d="{d}"/>'
def L(d, w=1.7): return f'<path d="{d}"/>' if w == 1.7 else f'<path stroke-width="{w}" d="{d}"/>'
def T(d): return L(d, 1.25)
def S(x, y, r): return f'<circle class="sn" cx="{x}" cy="{y}" r="{r}"/>'
def Y(d): return f'<path class="sn" d="{d}"/>'
def F(d): return f'<path fill="var(--ln)" stroke="none" d="{d}"/>'
def B(d, w=1.7): return P(d) + L(d, w)
M = {}
# one steaming cup: a pause
M['cup']=S(108,44,21)+P('M42 63C43 84 50 100 62 105H92C104 100 111 84 112 63Z')+L('M42 63C43 84 50 100 62 105H92C104 100 111 84 112 63')+B('M42 63C42 57 58 53.500 77 53.500S112 57 112 63 96 72.500 77 72.500 42 69 42 63Z')+T('M50 64.500C56 68 66 69.500 77 69.500S98 68 104 64.500')\
 +L('M111 69C124 66 130 74 126 83 122 91 112 94 105 92')+L('M30 112C46 119 108 119 126 111')+T('M44 115.500C60 111.500 94 111.500 110 115')+L('M69 45C62 37 74 31 68 21')+L('M84 44C78 37 89 31 84 23')
# two cups, face to face: a talk
M['cups']=S(80,39,19)\
 +B('M22 72C23 89 28 102 37 106H59C68 102 73 89 74 72Z')+B('M22 72C22 67.500 33 65 48 65S74 67.500 74 72 63 79 48 79 22 76.500 22 72Z')+L('M23 78C13 76 8 82 11 89 14 95 21 97 27 96')\
 +'<path fill="var(--ln)" d="M88 72C89 89 94 102 103 106H125C134 102 139 89 140 72Z"/>'+B('M88 72C88 67.500 99 65 114 65S140 67.500 140 72 129 79 114 79 88 76.500 88 72Z')+L('M139 78C149 76 154 82 151 89 148 95 141 97 135 96')\
 +L('M10 113C30 117.500 128 117.500 152 113')+T('M48 58C43 51 52 47 47 39')+T('M114 58C109 51 118 47 113 39')
# an open notebook and a pencil: writing
M['note']=S(112,40,20)+B('M36 32C52 27 86 24 101 26 103 26 104 27 104.500 29L114 96C114 99 113 100 111 100.500 95 100 62 104 47 108 44 109 43 108 42 106L34 36C34 34 34.500 33 36 32Z')\
 +T('M94 41C82 40 64 42 52 45')+T('M96 53C84 52 66 54 54 57')+T('M98 65C88 64 80 65 72 66')\
 +''.join(L(f'M{100+i*1.62:.1f} {33+i*11.6:.1f}c4-1.500 7.500-1 8 1.500s-3 3.500-6.500 2.500',1.4) for i in range(6))\
 +P('M126 62L133 67 92 111 84 113 86 105Z')+L('M126 62L133 67 92 111 84 113 86 105 126 62Z')+T('M121 68L128 73')+F('M87 108.500L84 113 89 111.500Z')+L('M22 116H60',1.4)
# a letter with a seal: something kind that is sent
M['letter']=S(48,40,19)+B('M34 50L124 40C126 40 127 41 127.500 43L133 96C133 98 132 99.500 130 99.500L42 109C40 109 38.500 108 38 106L32.500 53C32 51.500 33 50 34 50Z')+L('M34 52C50 66 68 78 78 80 90 78 108 62 126 42')+T('M40 107C50 96 58 87 64 76')+T('M131 98C118 90 106 82 95 72')\
 +S(80,79,8.5)+T('M8 82H24')+T('M13 93H27')+T('M18 71H26')
# a window at night
M['window']=P('M44 18H116V104H44Z')+S(96,42,15)+L('M44 104V20C44 18.500 45 18 46 18H114C115.500 18 116 18.500 116 20V104')+L('M80 18V104')+L('M44 61H116')+B('M34 104H126C127.500 104 128 105 127.500 107L126 110C125.500 111 125 111.500 124 111.500H36C35 111.500 34.500 111 34 110L32.500 107C32 105 32.500 104 34 104Z')\
 +P('M34 12C46 14 58 14 66 12 64 40 56 60 40 72 37 74 34 74 33 74Z')+L('M28 12H132')+L('M34 12C33 40 33 60 33 78')+L('M66 12C64 40 56 62 38 74')+T('M46 13C45 34 42 54 36 66')+T('M56 13C54 32 49 50 41 62')\
 +T('M88 76L91 76M89.500 74.500V77.500M104 84L107 84M105.500 82.500V85.500M58 86L61 86M59.500 84.500V87.500')
# a door ajar, light on the floor
M['door']=Y('M60 112L96 112 128 124 66 124Z')+B('M52 112V24C52 22 53 21 55 21H105C107 21 108 22 108 24V112Z')+P('M58 112V28H102V112Z')+L('M58 112V28H102V112')+'<path fill="var(--sn)" stroke="none" opacity="var(--dim)" d="M58 28H102V112H58Z"/>'+B('M102 28L76 36V121L102 112Z')+L('M83 81C84.500 80 86 80 86.500 81.500')+T('M81 46L97 41V68L81 72ZM81 84L97 79')+L('M20 112H52M108 112H140')
# stairs up to the sun
M['steps']=S(46,30,19)+P('M150 116V101H124V84H98V67H72V50H20V116Z')+L('M150 116V101H124V84H98V67H72V50H20V116')+L('M8 116H154')+T('M124 101V116M98 84V116M72 67V116')+L('M30 50V20')+B('M30 20C38 16 44 25 54 20V34C44 39 38 30 30 34Z')
# a young plant in a pot
M['plant']=S(110,42,20)+B('M52 80H108L101 110C100.500 113 98.500 115 95.500 115H64.500C61.500 115 59.500 113 59 110Z')+B('M48 72H112C113.500 72 114 73 114 74V79C114 80.500 113 81 112 81H48C47 81 46 80.500 46 79V74C46 73 47 72 48 72Z')+L('M80 72C79 56 81 42 78 26')\
 +B('M79.500 52C70 53 58 48 53 35 66 33 78 39 79.500 52Z')+T('M57 37.500C66 41 73 46 79 51')+B('M80 42C88 41 98 34 100 20 88 21 80 29 80 42Z')+T('M97.500 23C91 29 85 35 80.500 41')+B('M78 27C72 25 67 19 67 11 74 12 79 19 78 27Z')+T('M57 90C58 97 60 104 62 108')
# two rings that share a part
M['rings']=Y('M81 29.600A42 42 0 0 1 81 102.400 42 42 0 0 1 81 29.600Z')+L('M60 24C83 24 102 43 102 66.500S83 108 60 108 18 89 18 66 37 24.500 61 24')+L('M102 24C125 24 144 43 144 66S125 108 102 108 60 90 60 67 78 25 103 24')+T('M27 118H135')
# waves and a low sun
M['wave']=Y('M72.5 64.7A27 27 0 1 1 122.6 68.6L122.6 68.6 118.3 71.2 113.2 73.2 107.9 74.4 102.7 74.6 97.4 74.1 92.2 72.7 87.1 70.6 82.8 68.3 77.4 66.0Z')+L('M8 70C20 78 34 74 44 68S72 62 84 69 110 77 122 69 144 63 154 69')+L('M18 87C30 94 42 90 52 85S78 79 90 86 116 93 128 86 142 81 150 85')+L('M34 103C44 108 54 106 64 101S88 96 99 102 120 107 130 102')+T('M58 116C66 119 74 117 82 114S98 112 104 115')
# a pair of glasses: the same thing, seen anew
M['glasses']=P('M48 41A27 27 0 1 0 48.100 41ZM112 41A27 27 0 1 0 112.100 41Z')+S(118,65,12.5)+L('M89.500 82.500C98 77 108 80 117 85.500 123 88.800 129 88 132.800 85.200')+T('M96 90C106 87.500 118 90 124 92')\
 +L('M49 41C64 41 75 53 75 68S63 95 48 95 21 83 21 68 33 41 49.500 41',2)+L('M112 41C127 41 139 53 139 68S127 95 112 95 85 83 85 68 97 41 113 41',2)+L('M74.500 63C77 58 83 58 85.500 63',2)+L('M22 61C18 54 13 48 6 45',2)+L('M138 61C142 54 147 48 154 45',2)+T('M32 62C34 56 38 52 43 50.500')+T('M20 112H140')
# a clock with five lemon minutes
M['clock']=P('M80 18A46 46 0 1 0 80.100 18Z')+Y('M80 64V24A40 40 0 0 1 114.600 44Z')+L('M81 18C106 18 126 39 126 64S105 110 80 110 34 89 34 64 54 18.500 79 18')+''.join(L(f'M{80+39*math.sin(k*math.pi/6):.1f} {64-39*math.cos(k*math.pi/6):.1f}L{80+(33 if k%3==0 else 36)*math.sin(k*math.pi/6):.1f} {64-(33 if k%3==0 else 36)*math.cos(k*math.pi/6):.1f}',1.5) for k in range(12))\
 +L('M80 64V34',2)+L('M80 64L103 50.500',2)+F('M80 60.800A3.200 3.200 0 1 0 80.100 60.800Z')+L('M56 104L50 116M104 104L110 116')+T('M34 116H126')
# running shoes by the door
M['shoe']=S(44,46,19)+B('M34 92C34 84 35 74 37 67 42 70 52 70 58 64 64 72 74 80 88 83 104 86 124 87 132 96 134 99 134 102 133 104H36C34 101 34 97 34 92Z')+B('M33 104H134C136 104 137 106 136 109 135 112 133 114 129 114H40C35 114 32 110 33 104Z')+L('M58 64C60 70 60 78 58 84')+T('M37 78C44 81 52 81 58.500 78')+L('M66 74L74 68M74 79L82 73M83 82.500L91 77',1.5)+T('M112 87.500C108 92 107 98 108 103')+T('M50 109H122')
# a phone that sleeps under the moon
M['phone']=B('M54 14H102C107 14 110 17 110 22V108C110 113 107 116 102 116H54C49 116 46 113 46 108V22C46 17 49 14 54 14Z')+L('M71 21.500H85',1.5)+'<path fill="var(--sn)" stroke="none" d="M86 42A20 20 0 1 0 98 70 16 16 0 0 1 86 42Z"/>'+T('M64 98H92')+T('M118 40L123 40M120.500 37.500V42.500M34 70L38 70M36 68V72M126 66L129 66M127.500 64.500V67.500')+L('M20 116H140',1.4)
# two houses and the way between them
M['houses']=S(116,26,16)+B('M52 60V42H61V72')+B('M14 72L40 46 66 72V114H14Z')+L('M7 78L40 45 73 78',2)+B('M94 82L117 60 140 82V114H94Z')+L('M88 87L117 59 146 87',2)+L('M33 114V92H47V114')+Y('M108 90H126V103H108Z')+L('M108 90H126V103H108ZM117 90V103',1.4)+T('M28 68H35V75H28ZM45 68H52V75H45Z')+L('M4 114H156')+T('M50 121C64 118 72 124 84 121S104 118 114 121')
# two birds close together on a wire
M['birds']=S(80,40,25)+L('M4 94C50 102 110 102 156 94')+B('M46 70L18 104 25 107 54 90Z')+B('M66 97C50 97 40 86 42 71 44 58 53 50 62 51 70 52 74 59 73 67 72 78 74 88 66 97Z')+B('M114 72L142 105 135 108 106 91Z')+B('M94 97C110 97 119 87 117 73 115 60 107 53 98 54 90 55 87 62 88 69 89 79 86 89 94 97Z')\
 +L('M73 61L80 64.500 73 68')+L('M88 64L82 67.500 88 71')+F('M64 59A2 2 0 1 0 64.100 59ZM97 62A2 2 0 1 0 97.100 62Z')+T('M47 72C49 83 56 89 65 90')+T('M112 74C110 85 104 91 95 91')+L('M55 97V102M61 97.500V102.500M98 97.500V102.500M104 97V102',1.5)
# an umbrella: someone stands by you
M['umbrella']=S(116,36,19)+B('M26 72C28 44 50 24 78 24S128 44 132 72C124 65 114 65 106 72 98 65 87 65 79 72 71 65 60 65 52 72 44 65 34 65 26 72Z')+L('M78 24C62 34 53 52 52 72M80 24C94 34 104 52 106 72',1.4)+L('M79 16V24M79 72V105C79 115 65 115 65 105',2)+T('M18 38L14 48M32 18L28 28M12 66L8 76M56 6L53 14M146 50L142 60M150 78L146 88M16 92L12 102M146 104L142 114')
# a knot that comes loose
M['thread']=L('M48 60C30 52 34 32 54 32S76 60 56 72 22 66 30 46 66 36 72 56 48 90 34 78 40 42 62 46 74 82 52 84 26 58 44 48 82 60 70 78 60 98 78 98C96 98 92 74 108 74S126 88 140 84',1.9)+S(144,82,8)
# a signpost: two ways
M['sign']=S(112,34,19)+L('M79 14V116M83 14V116')+P('M79 14H83V116H79Z')+L('M79 15V116M83 15V116M79 15C79 12 83 12 83 15')+B('M88 28H42L30 39 42 50H88C89.500 50 90 49 90 48V30C90 29 89.500 28 88 28Z')+B('M74 60H120L132 71 120 82H74C72.500 82 72 81 72 80V62C72 61 72.500 60 74 60Z')+T('M46 39H80M84 71H114')+L('M56 116C64 113 98 113 108 116')
# a paper boat
M['boat']=S(114,38,20)+B('M80 26L112 78H48Z')+T('M80 26V78')+B('M20 70L48 78H112L140 70 118 104H42Z')+L('M48 78L62 104M112 78L98 104',1.4)+L('M8 108C20 114 32 112 42 107S66 103 78 108 104 114 116 108 140 103 152 108')+T('M34 119C44 122 54 120 64 117S86 116 96 119')
# a lamp that is switched off at the end of the day / a desk lamp
M['lamp']=Y('M52 58L18 116H100L82 46Z')+B('M46 60C44 46 54 32 70 28L88 46C84 60 66 68 52 64 49 63 47 62 46 60Z')+L('M79 37L112 56 98 104',2)+F('M112 52.500A3.600 3.600 0 1 0 112.100 52.500Z')+B('M78 116C78 108 86 104 98 104S120 108 120 116Z')+L('M10 116H146')
# two leaves that touch
M['leaves']=S(80,34,18)+B('M78 104C52 100 34 80 34 50 60 52 78 72 78 104Z')+B('M82 104C108 100 126 80 126 50 100 52 82 72 82 104Z')+T('M39 56C52 68 66 84 77 102')+T('M121 56C108 68 94 84 83 102')+T('M47 65C48 72 48 74 47 80M57 75C58 82 58 84 57 90M113 65C112 72 112 74 113 80M103 75C102 82 102 84 103 90')+L('M80 100V118')+T('M58 118H104')

# ---- for the parts of the analysis (`AN` in index.html), together with `thread` ----
# what lies under the ground: a young tree and its roots
M['roots']=S(112,31,19)+B('M80 58C79 48 81 40 79 30',1.7)+B('M80 45C70 46 58 41 54 29 67 27 78 34 80 45Z')+T('M58 31.5C66 35 73 40 79 44.500')+B('M80 37C80 26 89 17 102 17 101 29 92 37 80 37Z')+T('M98.500 20C92 25 86 31 81 36.500')\
 +L('M8 59C30 56.500 54 60 80 59S132 56.500 152 59')\
 +L('M80 59C80 72 77 84 80 97 81.500 104 80 111 78 119')+L('M80 66C70 76 54 72 42 82 35 88 31 95 22 97')+L('M80 71C92 80 106 75 118 85 125 91 130 97 139 98')+L('M79 86C70 92 62 94 57 104 55 109 51 113 46 115')+L('M79.500 92C89 97 97 98 103 107 106 112 110 115 115 116')\
 +T('M55 75C50 82 50 87 44 93')+T('M103 78C108 85 107 90 113 96')+T('M64 94C64 102 66 106 64 113')+T('M97 99C97 106 94 110 95 117')
# a shell that is open a little, and what it keeps
M['shell']=B('M27 77C15 66 16 50 24 42 25 31 36 23 47 24 55 14 71 12 80 18 89 12 105 14 113 24 124 23 135 31 136 42 144 50 145 66 133 77 116 69 98 67 80 67S44 69 27 77Z')\
 +T('M80 67V22')+T('M67 67.500C62 52 57 38 50 28')+T('M93 67.500C98 52 103 38 110 28')+T('M54 69C46 59 38 51 28 45')+T('M106 69C114 59 122 51 132 45')\
 +P('M27 77C44 69 62 67 80 67S116 69 133 77C130 88 118 92 80 92S30 88 27 77Z')\
 +B('M27 77C30 101 54 115 80 115S130 101 133 77C122 88 104 93 80 93S38 88 27 77Z')+T('M80 93V114')+T('M61 92C62 100 65 107 69 113')+T('M99 92C98 100 95 107 91 113')+T('M44 87.500C47 95 51 101 57 106.500')+T('M116 87.500C113 95 109 101 103 106.500')\
 +S(80,80,11.5)+T('M73.500 78C74.500 74.500 77 72.500 80 72.300')+T('M46 122H114')
# a way that begins here and goes to the light
M['road']=Y('M81 47A21 21 0 0 1 123 47Z')+L('M6 48C24 43 44 49 62 47.500 74 46.500 88 47 102 47S138 45 154 48')+T('M14 47C24 38 38 36 50 47')\
 +P('M98 48C90 55 60 58 58 69 56 80 104 80 104 93 104 106 60 108 38 122H108C126 114 144 106 142 91 140 78 88 78 88 68 88 60 102 56 106 48Z')\
 +L('M98 48C90 55 60 58 58 69 56 80 104 80 104 93 104 106 60 108 38 122')+L('M106 48C102 56 88 60 88 68 88 78 140 78 142 91 144 106 126 114 108 122')\
 +T('M97 54C93 58 82 60 77 64')+T('M73 69C74 74 84 77 92 79')+T('M103 81.500C112 84 122 87 123 92')+T('M122 97C119 104 107 109 96 114')\
 +T('M24 78C24 72 22 69 20 66M24 78C25 73 28 70 31 68M24 78V70')+T('M128 66C128 61 126 58 124 56M128 66C129 62 131 59 134 58')

# a receipt, torn off at the foot, with a lemon tick on it: the page of payment
M['slip']=B('M57 12L111 17C113.500 17.200 114.700 18.500 114.500 21L107 104.500L100.500 99 94 104.500 87.500 98.200 80.800 103.500 74.500 97 67.500 102 61.500 95.800 54.500 101 48 95L53.500 15C53.700 13 55 11.800 57 12Z')\
 +T('M65 28L99 31.200')+T('M64 39.500L84 41.400')+'<path stroke-width="1.6" stroke-dasharray=".1 5" d="M61.500 53L106 57.200"/>'+T('M60.500 66.500L76 68M88 69.200L101 70.400')+T('M59.500 78L70 79M84 80.300L92 81')+S(112,86,18.500)+L('M103.500 86.500L109.800 92.800 121 79.500',2.4)+L('M28 116H136')

OF = """
cups: soft_startup after_fight speaker_listener sex_talk i_position follow_up
cup: time_out fog_pause cool_down sc_break pair_up quiet_safety
note: deep_map thought_record name_it expressive bottom_line five_good balance_sheet track blame_pie
letter: thanks say_sorry dear_man reach_out friend_letter
window: calm_observer regret_use stimulus wind_down regret_lens
door: dream_behind direct_talk boundary detach_ritual small_trial
steps: ladder drop_safety small_wins values if_then woop
plant: who_am_i rebuild_trust needs3 fresh_start good_news
rings: attach_signal two_circles beside_them coping_fit
wave: need_under mindful_touch panic_surf slow_breath triangle_notice mindful oscillate
glasses: benefit_doubt check_story fair_witness reappraise third_person friend_view premortem
clock: pause_yes worry_time good_enough five_min
shoe: activation move pacing
phone: no_contact phone_fence
houses: whole_task two_homes step_back people_map
birds: repair five_one responsive
umbrella: affair_stages makes_sense ask_support slip_plan
thread: cycle_map rumination_switch solve
sign: stay_go brakes most_likely opposite good_enough_choice outside_view
boat: new_together emotion_coach repair_child solve_with_child uncertainty defusion
lamp: guilt_check outward experiment deed_not_self demands_resources
leaves: heal_injury sensate grounding forgive_self
"""
of = {i: k for k, v in (l.split(': ') for l in OF.strip().split('\n')) for i in v.split()}

# ---------- the two wide pictures ----------
f = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')
q = lambda p: f(p[0]) + ' ' + f(p[1])
def globe(cx, cy, R, tilt=24, lon0=8, step=20, lats=(-40, -20, 0, 20, 40, 60)):
    """the wire of a globe seen from a little above; every line is one arc of an ellipse"""
    t = math.radians(tilt); d = ''
    for la in lats:
        a = math.radians(la); rx = R * math.cos(a); ry = rx * math.sin(t); y = cy - R * math.sin(a) * math.cos(t); c = -math.tan(a) * math.tan(t)
        if c <= -1: d += f'M{f(cx-rx)} {f(y)}A{f(rx)} {f(ry)} 0 1 0 {f(cx+rx)} {f(y)} {f(rx)} {f(ry)} 0 1 0 {f(cx-rx)} {f(y)}'; continue
        l = math.acos(c); x = rx * math.sin(l); y += ry * math.cos(l); d += f'M{f(cx-x)} {f(y)}A{f(rx)} {f(ry)} 0 {int(l > math.pi/2)} 0 {f(cx+x)} {f(y)}'
    for k in range(180 // step):
        l = math.radians(k * step + lon0); n = (math.cos(l), math.sin(l) * math.sin(t), -math.sin(l) * math.cos(t)); s = math.hypot(n[0], n[1]); u = (-n[1] / s, n[0] / s)
        w = (-n[2] * u[1], n[2] * u[0], n[0] * u[1] - n[1] * u[0]); w = w if w[2] >= 0 else tuple(-v for v in w)
        a, b = (cx + R * u[0], cy - R * u[1]), (cx - R * u[0], cy + R * u[1]); side = (b[0] - a[0]) * (cy - R * w[1] - a[1]) - (b[1] - a[1]) * (cx + R * w[0] - a[0])
        d += f'M{q(a)}A{f(R)} {f(max(R * abs(n[2]), .01))} {f(math.degrees(math.atan2(-u[1], u[0])))} 0 {int(side <= 0)} {q(b)}'
    return d
def rock(u, s):
    """a point of the mountain: s = how far down (0 the summit, 1 the foot), u = from its left edge (-1) to its right one (1). Lines of one u run down like its ribs"""
    wl = 11 + 123 * s ** 1.09; wr = 13 + 132 * s ** 1.05
    return 118 + 3 * s + u * (wl if u < 0 else wr), 57 + 132 * s + (3.4 * u * u + (2.6 if u > 0 else 0) * u) * (1 - s) ** 3
SUN = S(198, 120, 25)
def damavand():
    top = [rock(u / 4, 0) for u in range(-3, 4)]; p = [rock(-1, s / 12) for s in range(12, -1, -1)] + top + [rock(1, s / 12) for s in range(13)]
    edge = 'M' + q(p[0]) + ''.join('Q' + q(p[i]) + ' ' + q(((p[i][0] + p[i+1][0]) / 2, (p[i][1] + p[i+1][1]) / 2)) for i in range(1, len(p) - 1)) + 'L' + q(p[-1])
    # snow: long fingers between the ribs, as on Damavand; short even teeth would make it Fuji
    tip = [(1, .47), (.86, .27), (.70, .60), (.55, .33), (.41, .50), (.27, .25), (.13, .74), (-.03, .31), (-.17, .55), (-.33, .28), (-.50, .68), (-.65, .31), (-.80, .52), (-.91, .27), (-1, .42)]
    snow = 'M' + q(rock(-1, .42)) + ''.join('L' + q(v) for v in [rock(-1, s / 20) for s in range(8, -1, -1)] + top + [rock(1, s / 20) for s in range(10)] + [rock(1, .47)])
    for i in range(len(tip) - 1):
        (a, s), (b, e) = tip[i], tip[i + 1]; up = i % 2 == 0
        snow += 'C' + q(rock(a + (b - a) * (.30 if up else .55), s + (e - s) * (.62 if up else -.10))) + ' ' + q(rock(a + (b - a) * (.45 if up else .70), s + (e - s) * (1.10 if up else .38))) + ' ' + q(rock(b, e))
    ribs = ''.join('M' + q(rock(u, a)) + 'Q' + q(rock(u * 1.03, (a + b) / 2)) + ' ' + q(rock(u, b)) for u, a, b in ((-.72, .66, .86), (-.30, .62, .80), (.30, .64, .84), (.62, .70, .86)))
    hill = 'M-6 176C26 163 56 167 90 174S152 184 190 174 268 158 300 163 340 172 360 169'
    fill = lambda k, d: f'<path fill="var(--{k})" stroke="none" d="{d}"/>'
    tree = lambda x, y, h, w: fill('m4', f'M{f(x)} {f(y)}C{f(x-w)} {f(y-h*.12)} {f(x-w)} {f(y-h*.55)} {f(x)} {f(y-h)} {f(x+w)} {f(y-h*.55)} {f(x+w)} {f(y-h*.12)} {f(x)} {f(y)}Z') + L(f'M{f(x)} {f(y)}V{f(y+5)}', 1.5)
    return SUN + fill('m3', 'M196 190C214 170 232 158 250 146 256 142 262 142 268 146 278 152 290 150 302 143 310 138 318 138 326 144 338 152 350 156 360 158V206H196Z') + fill('m1', edge + 'Z') + fill('pf', snow + 'Z')\
        + f'<path stroke-width="1.05" opacity=".5" d="{ribs}"/>' + L(edge, 1.5) + fill('m2', hill + 'V206H-6Z') + L(hill, 1.5) + '<path stroke-width="1.05" opacity=".5" d="M22 188C60 180 96 188 136 189M212 185C244 175 272 173 306 179"/>'\
        + tree(304, 162, 42, 7.5) + tree(320, 164.5, 32, 6) + tree(290, 161, 27, 5)
PLANE = 'M0-10C1.700-10 2.300-7 2.300-4L11 2.800V5.200L2.300 2.600V7L5 9.200V10.800L0 9.600-5 10.800V9.200L-2.300 7V2.600L-11 5.200V2.800L-2.300-4C-2.300-7-1.700-10 0-10Z'
def world(cx=112, cy=158, R=86):
    return SUN + f'<circle fill="var(--m1)" stroke="none" cx="{cx}" cy="{cy}" r="{R}"/><path stroke-width="1.05" opacity=".5" d="{globe(cx, cy, R)}"/><circle stroke-width="1.5" cx="{cx}" cy="{cy}" r="{R}"/>'\
        + '<path stroke-width="1.5" stroke-dasharray=".1 5.5" opacity=".8" d="M150 150C186 186 250 184 288 134"/><circle fill="var(--sn)" stroke="none" cx="150" cy="150" r="3.6"/>'\
        + f'<g class="fly"><path fill="var(--ln)" stroke="none" transform="translate(294 124) rotate(33) scale(1.12)" d="{PLANE}"/></g><path stroke-width="1.05" opacity=".5" d="M262 180H318M284 188H334"/>'
SCENE = {'ir': damavand(), 'world': world()}

def tidy(s):
    import re
    return re.sub(r'(\.\d*?)0+(?=[^\d]|$)', lambda m: '' if m.group(1) == '.' else m.group(1), s)

if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__)); known = {x['id'] for x in json.load(open(os.path.join(here, '../model/library.json'), encoding='utf-8'))['exercises']}
    bad = [i for i in of if i not in known] + [k for k in set(of.values()) if k not in M]; assert not bad, bad
    art = {k: tidy(v) for k, v in M.items()}
    s = '// Small drawings for the exercises and the analysis, and the two wide ones of the page of payment, written by tools/small.py. Never edit this file by hand.\nwindow.AZNO_ART = ' + json.dumps({'art': art, 'of': of, 'scene': {k: tidy(v) for k, v in SCENE.items()}}, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(os.path.join(here, '../art/small.js'), 'w', encoding='utf-8').write(s); print(f'art/small.js  {len(art)} drawings for {len(of)} of {len(known)} exercises, {len(s) / 1024:.1f} KB; without one: {sorted(known - set(of))}')
    if len(sys.argv) > 1:
        o = '<!doctype html><meta charset="utf-8"><style>.sn{fill:var(--sn);stroke:none}</style><body style="margin:0;background:#F7F5F0;font:12px sans-serif">'
        for bg, ln, pf, dim in (('#CCD7CE', '#244B63', '#F7F5F0', .55), ('#C5D6DA', '#244B63', '#F7F5F0', .55), ('#244B63', '#F7F5F0', '#244B63', .9)):
            o += '<div style="display:grid;grid-template-columns:repeat(7,176px);gap:8px;padding:8px">' + ''.join(f'<div style="background:{bg};border-radius:18px;padding:8px;color:{ln}"><svg viewBox="0 0 160 130" width="160" height="130" style="display:block;--ln:{ln};--pf:{pf};--sn:#F5D95B;--dim:{dim}" fill="none" stroke="{ln}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{v}</svg>{k}</div>' for k, v in art.items()) + '</div>'
        open(sys.argv[1], 'w', encoding='utf-8').write(o)
