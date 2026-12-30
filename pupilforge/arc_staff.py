"""Small, posed figures seen through the bend and bookshop windows."""
from math import cos, pi, sin, sqrt

from .city import Face


def phase(frame, room):
    # The gap between the two actions is the time spent under the viaduct.
    start, end = (70, 110) if room == 'service' else (153, 192)
    return max(0., min(1., (frame - start)/(end - start))) * 12


def _ease(x):
    t = min(1., max(0., x))
    return t*t*(3 - 2*t)


def build(mesh, room, key):
    """Carry a tea tray or stack books. All points are in unbent road space."""
    tea = room == 'service'
    # Local X follows the counter to the left. Positive Y points into the room.
    if tea:
        wall = Face(mesh, 20.6, 43., -.196)
        floor, start, depth = 9.01, -1.85, 1.636
    else:
        wall = Face(mesh, -12.47, 143.60, 0.)
        floor, start, depth = 6.895, 1.11, 0.

    def pos(x, y, z):
        return wall.at(start-x, depth-y, floor+z)

    def limb(a, b, ra, rb, mat, sides=7):
        # A fixed shoulder axis avoids twists when a sleeve pitches past vertical.
        dx, dy, dz = (v-u for u,v in zip(a,b))
        h = sqrt(dx*dx+dz*dz)
        norm = sqrt(h*h+dy*dy)
        ux, uz = dz/h, -dx/h
        vx, vy, vz = dy*uz/norm, h/norm, -dy*ux/norm
        def ring(o, r):
            x,y,z = o
            return [pos(x+r*(ux*c+vx*s), y+r*vy*s, z+r*(uz*c+vz*s)) for c,s in circle]
        circle = [(cos(i*2*pi/sides),sin(i*2*pi/sides)) for i in range(sides)]
        p,q = ring(a,ra),ring(b,rb)
        for j in range(sides):
            mesh.quad(p[j-1],p[j],q[j],q[j-1],mat)
            mesh.tri(pos(*a),p[j],p[j-1],mat)
            mesh.tri(pos(*b),q[j-1],q[j],mat)

    def oval(p, radii, mat):
        mesh.ball(pos(*p),radii,mat,8,5)

    def parcel(x,y,z,w,d,h,mat):
        mesh.box(pos(x,y,z),(w,d,h),mat,wall.yaw)

    hair = mesh.mat((.022,.015,.013),.68,emit=(.008,.005,.003))
    skin = mesh.mat((.34,.17,.088),.53,emit=(.068,.029,.014))
    coat = mesh.mat((.035,.072,.085) if tea else (.127,.070,.043),
                    .61,emit=(.016,.018,.018) if tea else (.036,.016,.008))
    linen = mesh.mat((.57,.47,.32),.85,emit=(.156,.099,.051))
    apron = mesh.mat((.045,.035,.035),.63,emit=(.009,.006,.005))
    lacquer = mesh.mat((.192,.043,.017),.32,emit=(.062,.011,.004))
    paper = mesh.mat((.743,.655,.484),.49,emit=(.30,.224,.141))
    # Three short steps. Plant each heel while the weight moves over it.
    walk = min(3.,key/2.5)
    stride = .437 if tea else .49
    bend = _ease((key-6)/5)
    lift = _ease((key-9)/3)
    x = stride*walk
    sway = .027*cos(pi*walk)
    z = .914-.026*cos(2*pi*walk)-.066*bend+.019*lift
    for i, side in enumerate((-1,1)):
        run = walk-i
        step = _ease(run) + _ease(run-2)
        reach = max(0.,min(3.,2*step+i-.5))
        foot = (reach*stride, .095*side, .094+.071*sin(pi*step)**2)
        a = (x, sway+.084*side, z)
        knee = (.13+.52*a[0]+.48*foot[0], .086*side, .485+.034*sin(pi*step)**2-.045*bend)
        limb(a,knee,.108,.082,apron)
        limb(knee,foot,.082,.047,apron)
        oval((foot[0]+.047,foot[1],foot[2]-.033),(.14,.058,.062),hair)
    # A bow lowers the shoulder line ahead of the pelvis. Counter-rotate the
    # head slightly toward the tray. Keep the tray level as both elbows flex.
    dx = .036+.29*bend-.084*lift
    dy = -.052-.068*bend
    chest = (x+dx, sway+dy, z+.487-.128*bend+.036*lift)
    limb((x,sway,z-.087),chest,.144,.183,coat,10)
    limb((x-.01,sway,z-.216),(x+dx*.31,sway+dy*.31,z+.126),.182,.15,apron,10)
    sx,sy,sz = chest
    head = (sx+.046+.086*bend,sy-.019,sz+.175-.048*bend)
    limb(chest,head,.091,.066,linen)
    hx,hy,hz = head
    oval(head,(.093,.09,.129),skin)
    oval((hx-.031,hy+.006,hz+.046),(.115,.109,.114),hair)
    oval((hx+.079,hy-.029,hz-.021),(.032,.031,.038),skin)
    if tea:
        oval((hx-.124,hy+.019,hz+.084),(.071,.077,.067),hair)
    # The front edge reaches the ledge. On the return the wrists withdraw.
    tray_x = x+.405+.238*bend
    tray_y = -.123-.277*bend if tea else -.106-.34*bend
    tray_z = (1.108-.389*bend) if tea else (1.157-.226*bend)
    for side in (-1,1):
        shoulder = (sx+.035*side*cos(pi*walk),sy+.161*side,sz-.046)
        wrist = (tray_x-.058-.121*lift,tray_y+.137*side,tray_z+.03*lift)
        elbow = (sx+.067,sy+.214*side-.097*bend,sz-.319+.09*bend)
        limb(shoulder,elbow,.094,.07,coat)
        limb(elbow,wrist,.073,.052,linen if not tea else coat)
        oval(wrist,(.069,.048,.051),skin)
    parcel(tray_x,tray_y,tray_z+.018,.369,.256,.035,lacquer)
    if tea:
        for offset in (-.092,.092):
            oval((tray_x+offset,tray_y,tray_z+.082),(.058,.059,.058),paper)
    else:
        for i in range(3):
            parcel(tray_x+.007*i,tray_y,tray_z+.056+i*.049,.273,.193,.041,paper)
            parcel(tray_x,tray_y,tray_z+.079+i*.049,.283,.198,.009,coat)
