"""Optional right screen surround for the wider boulevard eye positions."""


def surround(m):
    """Add a swept A-pillar, scuttle corner and belt moulding to the cabin."""
    pad = m.mat((.025,.026,.027),.69,kind=5)
    cloth = m.mat((.043,.042,.040),.76,kind=5)
    shade = m.mat((.014,.016,.017),.63,kind=5)
    rubber = m.mat((.008,.009,.010),.57)
    satin = m.mat((.044,.049,.052),.36,.32)
    frit = m.mat((.004,.005,.006),.18,.038)

    def loft(rows, finishes):
        for front,back in zip(rows,rows[1:]):
            for j,finish in enumerate(finishes):
                m.quad(front[j],back[j],back[j+1],front[j+1],finish)

    # The narrow forward edge is embedded in the glass seal. Wrap the cloth
    # around the inner radius before the rubber return to the door aperture.
    stations = (
        (.627,.926,.772,1.48),(.606,.874,.857,1.30),
        (.596,.835,.911,1.16),(.594,.769,.978,1.066),
        (.588,.665,1.071,1.),(.581,.548,1.178,.948),
        (.566,.420,1.301,.936),(.542,.308,1.414,.956),
        (.518,.209,1.525,1.026),(.493,.118,1.622,1.197),
        (.473,.046,1.671,1.438),(.462,-.026,1.701,1.591))
    profile = ((.005,.013),(0,.005),(.001,-.005),(.002,-.009),
               (-.009,-.015),(-.021,-.024),(-.031,-.038),
               (-.033,-.061),(-.028,-.088),(-.018,-.103),
               (-.008,-.105),(-.001,-.111),(.004,-.121),(.016,-.122))
    loft([[(x+dx*scale,y+.66*dy*scale,z) for dx,dy in profile]
          for x,y,z,scale in stations],
         (frit,frit,satin,rubber,shade,cloth,cloth,cloth,shade,rubber,
          satin,rubber,frit))

    # Continuous cowl return. The forward edge runs under the existing
    # bonnet; the rear edge is buried beneath the rolled pad at the demister.
    rows = []
    for x,y,z in ((.356,1.051,.796),(.422,1.026,.821),
                  (.478,.994,.848),(.527,.956,.868),
                  (.564,.919,.884),(.596,.880,.894),(.629,.835,.897)):
        rows.append([(x,1.204,.646),(x,1.124,.706),(x,y+.024,z-.029),
                     (x,y+.012,z-.008),(x,y+.005,z),(x,y-.013,z+.004),
                     (x,.801,.852),(x,.702,.822),(x,.591,.724)])
    loft(rows,(rubber,rubber,frit,frit,satin,shade,pad,pad))

    # Door cap and the triangular sail below the quarter light. The inner
    # pad wraps down inside the door while the outer glass run stays narrow.
    shoulder = []
    for y,z in ((.801,.875),(.75,.895),(.677,.911),(.534,.921),
                (.338,.923),(.083,.918),(-.121,.915)):
        shoulder.append([(.524,y,.55),(.525,y,z-.059),(.531,y,z-.03),
                         (.542,y,z-.019),(.566,y,z-.012),(.589,y,z-.009),
                         (.596,y,z+.001),(.604,y,z+.004),(.611,y,z-.003),
                         (.622,y,z-.022),(.622,y,.55)])
    loft(shoulder,(shade,pad,pad,pad,pad,rubber,satin,rubber,frit,shade))
    m.quad((.585,.509,.903),(.565,.657,1.012),
           (.573,.721,.925),(.603,.777,.865),shade)
    m.quad((.585,.509,.903),(.565,.657,1.012),
           (.571,.660,1.019),(.589,.506,.907),rubber)
