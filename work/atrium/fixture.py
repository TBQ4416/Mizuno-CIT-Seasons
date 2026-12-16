from cast import *
def pilot():
 s=L()
 s.box(-24,0,-4,24,0,14,'birch_planks')
 for n,i in enumerate((1,4,628,130,510,121,1009,1010,994,206,1043,1007,304,38,1029,195,518)):
  s.d(i,-20+n*2,3,5)
 s.box(-20,1,10,20,4,10,'brick_block')
 s.labelpoint(2,2,10,'自由试装\n筑梦庭院\n点击进入')
 s.sign(-2,2,11,'水野四季馆')
 s.p(7,1,7,B('chest',**{'minecraft:cardinal_direction':'south'}));fixtures.append([7,1,7,['carrot','noteblock','mzc:rotator']])
if __name__=='__main__':
 pilot();cast('tester')

