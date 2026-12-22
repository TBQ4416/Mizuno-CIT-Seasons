// 150 BPM at 20 ticks/s. All poses are absolute so a slow server can skip
// directly to the correct beat. The east and west trios mirror the centre aisle.
const tau=2*Math.PI;
const wave=t=>Math.sin(tau*t);
const ease=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
const mix=(a,b,t)=>a+(b-a)*t;
const yaw=angle=>Math.atan2(Math.sin(angle),Math.cos(angle))*360/tau;
const step=t=>t-.26*wave(t)/tau;

// 14 + 24 + 24 + 24 bars of dancing, then a four-bar bow.
const wreath=56, bridge=152, finale=248, bow=344;
export function danceMode(tick){
    return tick>=bow*8?2:tick>=finale*8?4:tick>=bridge*8?3:tick>=wreath*8?1:0;
}

// Output order corresponds to wardrobe numbers 58..69, two per couple.
export function formation(tick){
    const beat=Math.max(0,Math.min(bow,tick/8)), poses=[];
    for(const wing of [-1,1])for(let k=0;k<3;k++){
        const start=.25+k/3, direction=k===1?-1:1;
        const delay=(wing<0?k:2-k)*2;
        let arc=start, angle=start-.25, radius=.86;
        let rx=2.82, rz=3.1, sway=0, column=0, salute=0, solo=0;
        if(beat<wreath){
            // Invitation: step together, open, then circle one's own partner.
            // Each couple starts its travelling turn two beats after the last.
            const t=beat/wreath;
            const moving=ease(beat/8)*ease((wreath-beat)/8);
            angle+=direction*(2*step(t)+.044*wave((beat-delay)/8)*moving);
            arc+=.043*wave(t)*moving;
            radius+=.15*wave((beat-delay)/8)*moving;
            sway=.28*wave((beat-delay)/16)*moving;
        }else if(beat<bridge){
            // Waltz around two wreaths. Neighbouring couples pass in counter-
            // rotation, alternating between close and open holds.
            const t=beat-wreath, moving=ease(t/8)*ease((96-t)/8);
            arc+=step(t/96);
            angle+=direction*6*step(t/96);
            const pulse=wave((t-delay)/16)*moving;
            rx+=.23*pulse;
            rz-=.36*pulse;
            radius+=.12*wave((t-delay)/8)*moving;
            sway=.13*wave(t/4)*moving;
        }else if(beat<finale){
            // The trios stretch into two lines. Partners face one another,
            // then one turns beneath a raised hand and the other answers.
            const t=beat-bridge;
            column=ease(t/16)*ease((96-t)/16);
            const sideStep=wave((t-delay)/16)*column;
            angle=mix(angle,0,column)+.035*sideStep;
            radius+=.13*wave((t-delay)/8)*column;
            sway=1.32*sideStep*ease((column-.8)/.2);
            solo=t-16-delay;
        }else{
            // Reverse the travelling turns, open a lane, face the audience.
            const t=beat-finale;
            arc-=step(Math.min(t/80,1));
            angle+=direction*5*step(Math.min(t/80,1));
            const moving=ease(t/8)*ease((80-t)/8);
            radius+=.15*wave((t-delay)/8)*moving;
            rx-=.38*wave(t/16)*moving;
            rz+=.24*wave(t/16)*moving;
            column=ease((t-80)/10);
            angle-=column*(start-.25);
            salute=ease((t-88)/8);
            // A short step apart clears the raised sleeves while the pair
            // turns from facing one another to facing the audience.
            radius+=.16*salute;
        }
        // The rear couple moves back before the middle couple slides across.
        const cx=6.5+mix(rx*Math.cos(tau*arc),0,column*column)+sway;
        const cz=-164.5+mix(rz*wave(arc),[3.36,-3.36,0][k],1-(1-column)**2);
        for(const side of [1,-1]){
            const x=.5+wing*(cx+side*radius*Math.cos(tau*angle));
            const z=cz+side*radius*wave(angle);
            let facing=angle+side*.25*(1-salute);
            if(solo>0){
                const offset=side>0?0:8;
                for(let j=0;j<3;j++)facing+=side*ease((solo-offset-16*j)/8);
            }
            poses.push([x,71,z,yaw(wing*tau*facing)]);
        }
    }
    return poses;
}
