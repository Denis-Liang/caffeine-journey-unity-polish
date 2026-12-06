"""Side elevations visible from the front desk and reverse walking camera."""
import math,random
def streets(g,room):
    london=room=='londonCoffee';milan=room=='milan'
    rng=random.Random(1713 if london else 1961 if milan else 1986)
    g.part='Subgrade spanning the street and adjoining shop foundations'
    g.board((0,0,-.33),(180,180,.20),'HearthStone')
    g.part='Side light – west window bays and deep timber reveals'
    sill=1.18 if london else .89
    post='FrenchPolish' if london else 'OldBrass' if milan else 'BottleGreen'
    # West side: the service area has a wall at the walking boundary, with explicit openings.
    # Broad field of view in a London action shot looks through this elevation.
    for k in range(5):
        y=-4.24+k*1.88
        g.board((-4.52,y,sill/2),(.18,1.87,sill),'PubElm' if london else 'HearthStone' if milan else 'BottleGreen')
        g.board((-4.52,y,3.16),(.18,1.87,.74),'FrenchPolish' if london else 'LetterCream')
        g.board((-4.43,y-.90,1.86),(.224,.14,2.09),post)
        for z in (sill,2.20,2.77):g.board((-4.412,y,z),(.115,1.76,.063),post)
        for j in (-.53,0,.53):g.board((-4.428,y+j,(sill+2.78)/2),(.051,.036,2.78-sill),post)
        g.board((-4.355,y,sill-.032),(.33,1.92,.077),'PubElm' if london else 'HearthStone')
    g.part='Street façade seen in profile – deep recesses, lintels and paving'
    # The far side of the lane. The on-screen foreground sash is distinct from the opposite façades.
    for k in range(6):
        y=-9.0+k*3.24;h=rng.uniform(5.45,7.35)
        mat='BrickSienna' if london or not milan else 'LetterCream'
        g.board((-8.77,y,h/2-.01),(1.32,3.20,h),mat)
        for level,z in enumerate((1.29,3.28,5.25)):
            for dy in (-.76,.69):
                if z+.63>h:continue
                g.board((-8.087,y+dy,z),(.13,.88,1.29),'LampBlack')
                g.board((-8.009,y+dy,z),(.034,.78,1.13),'WindowBottle')
                for yy in (-.416,.0,.416):g.board((-7.989,y+dy+yy,z),(.062,.031,1.20),'CanvasOat')
                g.board((-7.985,y+dy,z+.055),(.062,.837,.036),'CanvasOat')
                g.board((-7.983,y+dy,z-.651),(.23,1.02,.083),'HearthStone')
                if milan:
                    for yy in (-.62,.62):g.board((-8.022,y+dy+yy,z),(.075,.29,1.30),'BottleGreen')
        for z in (2.16,h-.14,h+.04):g.board((-8.014,y,z),(.26,3.27,.105),'HearthStone' if london else 'CanvasOat')
        if london:
            for zt in range(4):
                g.board((-8.16-.05*zt,y+(k%2)*.40,h+.18+zt*.16),(.48,.52,.17),'BrickSienna')
        if not london:
            for j in range(9):
                yy=y-1.39+j*.34
                g.polygon([(-8.04,yy,2.37),(-7.56,yy,2.13),(-7.56,yy+.339,2.13),(-8.04,yy+.339,2.37)],'CanvasOat' if (j+k)%3 else 'BottleGreen')
    g.board((-6.39,0,-.036),(3.87,27,.077),'HearthStone' if london else 'FirFloor')
    g.part='Street approach – pilasters, roof soffit and exterior lintels'
    for x in (-3.88,-1.16,1.54,4.12):
        for yy in (4.46,-4.95):
            px=.89 if yy<0 and x==1.54 else x
            g.board((px,yy,1.78),(.105,.17,3.53),post)
            g.board((px,yy,.24),(.16,.20,.47),'HearthStone')
    g.board((0,-4.92,3.32),(8.75,.23,.28),post)
    for x in (-3.48,-2.35,-1.22,-.09,1.04,2.17,3.30):
        # A shallow ceiling well keeps open windows as the main sources in the default play camera.
        g.board((x,1.86,3.71),(.091,5.94,.129),post)

