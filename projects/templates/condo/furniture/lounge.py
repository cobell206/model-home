"""Rounded upholstery and two nesting tables, in back-edge coordinates."""
from housekit.geom import rrect


def cushion(m,x,y,z,w,d,h,tint):
    rings = [rrect(x+t,y+t,x+w-t,y+d-t,.048,z+dz,n=5)
             for t,dz in [(.035,0),(.008,.02),(0,.05),(0,h-.05),(.008,h-.02),(.035,h)]]
    m.loft(rings,tint,crease=85)


def seat(m,width,count,color):
    a = width/2
    for x in (.12-a,a-.12):
        for y in (.15,.77):
            m.cyl((x,y,0),.03,.16,"walnut",seg=10)
        cushion(m,x-.09,.04,.22,.18,.84,.46,color)
    cushion(m,.06-a,.06,.135,width-.12,.8,.185,color)
    w = (width-.44)/count
    for i in range(count):
        x = .225-a+i*w
        cushion(m,x,.22,.32,w-.01,.68,.165,color)
        cushion(m,x,.015,.32,w-.01,.218,.56,color)
    cushion(m,.24-a,.24,.485,.32,.17,.31,"cream" if count==1 else "coral")


def rug(m):
    m.box(-1.48,0,.002,1.48,2.86,.014,"cream")
    for y in (.12,.19,2.65,2.72):
        m.box(-1.475,y,.014,1.475,y+.028,.016,"walnut")


def table(m):
    for x,y,r,h,tint in [(.03,.5,.41,.405,"walnut"),(-.27,.095,.245,.29,"opal")]:
        m.cyl((x,y,.014),r*.46,h-.014,"peacock",seg=24)
        m.cyl((x,y,h),r,.042,tint,bev=.012)
    m.box(-.175,.46,.447,.12,.663,.477,"opal")
    m.box(-.14,.48,.477,.13,.65,.496,"sunny")


ITEMS = {
    "sofa": ("seat", {"width":2.24, "count":2, "color":"marine"}),
    "chair": ("seat", {"width":1.03, "count":1, "color":"coral"}),
    "rug": ("rug", {}),
    "table": ("table", {})
}
FOOT = {"sofa":(-1.12,0,1.12,.9), "chair":(-.515,0,.515,.9), "table":(-.515,-.15,.44,.91)}
