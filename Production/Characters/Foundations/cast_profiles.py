"""Cast direction. Coordinate-based proportions are local to facial anatomy, preserving eye registration."""
import numpy as np
ROLES=[
    ('Seller','KyoSeller','asian-male-old','old_asian_male'),
    ('Porter','KyoPorter','asian-male-young','middleage_asian_male'),
    ('Poet','KyoPoet','asian-male-young','young_asian_male'),
    ('Observer','JourneyObserver','caucasian-male-young','middleage_caucasian_male'),
    ('AHePick','AHe','asian-female-young','middleage_asian_female'),
    ('TeaMakerRoast','JiangnanMaker','asian-male-old','middleage_asian_male'),
    ('HuishanCompanion','HuishanPainter','asian-male-young','young_asian_male'),
    ('TeaInnMerchant','TeaInnHost','asian-male-old','old_asian_male'),
    ('LondonKeeperPour','LondonKeeper','caucasian-male-old','middleage_caucasian_male'),
    ('LondonReaderPost','LondonReader','caucasian-male-young','young_caucasian_male2'),
    ('LondonCompanion','LondonCompanion','caucasian-male-old','old_caucasian_male'),
    ('MilanBaristaLock','MilanBarista','caucasian-female-young','middleage_caucasian_female'),
    ('SeattleBarista','SeattleBarista','caucasian-male-young','young_caucasian_male'),
    ('SeattleGuest','SeattleGuest','caucasian-female-young','young_caucasian_female2'),
]
# cheek width, jaw width, chin length, nose bridge prominence, lip inclination, ear projection
SHAPES={
    'AHePick':(-.040,-.065,-.004,-.0017,.0006,-.0017),
    'TeaMakerRoast':(.075,.103,-.002,.0028,-.0012,.0020),
    'HuishanCompanion':(-.045,-.110,.006,.0022,.0008,-.0022),
    'TeaInnMerchant':(.035,.045,.002,-.002,.0005,.0042),
    'LondonKeeperPour':(.084,.120,.0006,.0028,-.0012,.003),
    'LondonReaderPost':(-.065,-.095,.0065,.0038,.0012,-.0008),
    'LondonCompanion':(.088,-.014,-.003,.0007,.0007,.0022),
    'MilanBaristaLock':(.022,-.017,.0028,.0035,-.0006,-.0009),
    'SeattleBarista':(-.045,.092,-.0007,-.0012,.0012,.001),
    'SeattleGuest':(-.040,-.068,-.0035,-.0022,.0007,-.0012),
}
def sculpt(role,points):
    if role not in SHAPES:return
    cheek,jaw,chin,nose,lip,ear=SHAPES[role];x,y,z=points.T.copy()
    face=np.exp(-((y+.118)/.092)**2)
    points[:,0]+=x*face*(cheek*np.exp(-((z-1.54)/.022)**2)+jaw*np.exp(-((z-1.474)/.029)**2))
    points[:,2]-=chin*np.exp(-((z-1.464)/.030)**2)*face
    points[:,1]-=nose*np.exp(-(x/.022)**2-((z-1.543)/.034)**2)*face
    points[:,2]+=lip*(1-np.exp(-(x/.014)**2))*np.exp(-(x/.032)**2-((z-1.505)/.014)**2)*face
    points[:,0]+=np.sign(x)*ear*np.exp(-((abs(x)-.079)/.011)**2-((y+.025)/.026)**2-((z-1.54)/.043)**2)

