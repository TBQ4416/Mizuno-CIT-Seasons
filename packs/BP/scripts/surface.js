// One block ID. Native yaw on the ground/ceiling, native roll on the wall.
// 0 floor, 1 ceiling, 2..5 wall quadrants. The four existing sub-angles
// select a mesh inside the quadrant. Cardinal direction stays on the support.
const mode="mzc:surface", turn="mzc:turn", direction="minecraft:cardinal_direction";

export function mountSurface(perm, face, wall) {
    if(wall)return perm.withState(mode,2).withState(direction,wall).withState(turn,0);
    return perm.withState(mode,face==="down"?1:0);
}

export function turnOnWall(b,sign) {
    const p=b.permutation, quadrant=p.getState(mode)-2;
    const step=(quadrant*4+p.getState(turn)+16+sign)%16;
    b.setPermutation(p.withState(mode,2+Math.floor(step/4)).withState(turn,step%4));
    return {angle:step*22.5,step:1};
}

// Effect points in pixels relative to the supporting face. Local +Y points
// out of the support. The life ring clasp lies on the original -Z side.
export function surfacePoint(b,x,y,z) {
    const p=b.permutation, surface=p.getState(mode);
    const i=["north","east","south","west"].indexOf(p.getState(direction));
    const sub=p.getState(turn);
    let h=x, up=y, depth=z, yaw=i*Math.PI/2;
    if(surface>=2){
        const angle=((surface-2)*4+sub)*Math.PI/8;
        const c=Math.cos(angle),s=Math.sin(angle);
        h=x*c-z*s;
        up=8-z*c-x*s;
        depth=y-8;
    }else{
        yaw+=[0,1,2,-1][sub]*Math.PI/8;
        if(surface===1){
            if(b.typeId!=="mzc:spruce_leaves_3")h=-x;
            up=16-y;
        }
    }
    const c=Math.cos(yaw),s=Math.sin(yaw);
    return {x:b.x+.5+(h*c-depth*s)/16, y:b.y+up/16, z:b.z+.5+(h*s+depth*c)/16};
}
