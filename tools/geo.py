"""Map projections and the map windows of one resort. The resort file is named in the environment: RESORT=tools/resorts/NAME.json"""
import os,json,math
def lv95(lon,lat): # WGS84 -> Swiss LV95 (swisstopo approximate formulas, ~1 m)
    p=(lat*3600-169028.66)/10000; l=(lon*3600-26782.5)/10000
    E=2600072.37+211455.93*l-10938.51*l*p-0.36*l*p*p-44.54*l**3
    N=1200147.07+308807.95*p+3745.25*l*l+76.63*p*p-194.56*l*l*p+119.79*p**3
    return E,N
def l93(lon,lat): # WGS84 -> French Lambert-93 (IGN's published constants)
    e=.0818191910428158;n=.7256077650532670;c=11754255.4260960;x=700000.;y=12655612.0498760;f=math.radians(lat)
    q=math.log(math.tan(math.pi/4+f/2)*((1-e*math.sin(f))/(1+e*math.sin(f)))**(e/2));g=n*math.radians(lon-3)
    return x+c*math.exp(-n*q)*math.sin(g),y-c*math.exp(-n*q)*math.cos(g)
def utm(zone):
    def f(lon,lat): # WGS84 -> UTM (Krueger series, better than 1 mm)
        a=6378137.;fl=1/298.257222101;n=fl/(2-fl);A=a/(1+n)*(1+n*n/4+n**4/64);al=[n/2-2*n*n/3+5*n**3/16,13*n*n/48-3*n**3/5,61*n**3/240];p=math.radians(lat);l=math.radians(lon-(zone*6-183));k=2*math.sqrt(n)/(1+n);t=math.sinh(math.atanh(math.sin(p))-k*math.atanh(k*math.sin(p)));x=math.atan2(t,math.cos(l));y=math.atanh(math.sin(l)/math.sqrt(1+t*t))
        return 500000+.9996*A*(y+sum(al[j]*math.cos(2*(j+1)*x)*math.sinh(2*(j+1)*y) for j in range(3))),.9996*A*(x+sum(al[j]*math.sin(2*(j+1)*x)*math.cosh(2*(j+1)*y) for j in range(3)))
    return f
C=json.load(open(os.environ['RESORT']))
to={2056:lv95,2154:l93,25832:utm(32),25833:utm(33),32634:utm(34),32638:utm(38)}[C['epsg']]
(FW,FN),(MW,MN),(SW,SN),(CW,CN)=C['far'],C['mid'],C['sat'],C['cop']   # west and north edge of: far window (20.48 km), near window (6.4 km), satellite (22 x 24 km), rest of the world (81.92 km)
