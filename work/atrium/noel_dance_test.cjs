// Standalone choreography regression and renderer input. No Bedrock installation.
const fs=require("node:fs"), path=require("node:path");
const assert=require("node:assert/strict");
const source=fs.readFileSync(path.join(__dirname,"noel_dance.js"),"utf8");
const frames=2880;

async function run(){
    const {formation,danceMode}=await import("data:text/javascript;base64,"+Buffer.from(source).toString("base64"));
    const [option,input]=process.argv.slice(2);
    if(option){
        const n=Number(input);
        assert(Number.isSafeInteger(n)&&n>=0&&n<=frames,"expected an integer tick or stride");
        if(option==="--frame")return console.log(JSON.stringify(formation(n)));
        assert(option==="--frames"&&n>0,"expected --frame <tick> or --frames <stride>");
        return console.log(JSON.stringify(Array.from({length:Math.ceil(frames/n)},(_,i)=>formation(i*n))));
    }
    let nearest=Infinity,aisle=Infinity,edge=Infinity,speed=0,turn=0,previous;
    const cues=[];
    for(let tick=0;tick<frames;tick++){
        const line=formation(tick);
        assert.equal(line.length,12);
        if(!tick||danceMode(tick)!==danceMode(tick-1))cues.push([tick,danceMode(tick)]);
        for(let i=0;i<line.length;i++){
            const [x,y,z,yaw]=line[i];
            assert.equal(y,71);
            assert(Number.isFinite(x+z+yaw));
            aisle=Math.min(aisle,Math.abs(x-.5)-1.5);
            edge=Math.min(edge,x+11,12-x,z+170,-159-z);
            for(let j=0;j<i;j++)nearest=Math.min(nearest,Math.hypot(x-line[j][0],z-line[j][2]));
            if(previous){
                const [u,,v,angle]=previous[i];
                speed=Math.max(speed,20*Math.hypot(x-u,z-v));
                turn=Math.max(turn,Math.abs((yaw-angle+540)%360-180));
            }
        }
        previous=line;
    }
    console.log({frames,nearest,aisle,edge,speed,turn,cues});
    assert.deepEqual(cues,[[0,0],[448,1],[1216,3],[1984,4],[2752,2]]);
    assert(nearest>1.3&&aisle>.7&&edge>.7,"couple, aisle or perimeter clearance");
    assert(speed<2.51&&turn<8.47,"travel or turning speed exceeds the long version");
    assert.deepEqual(formation(2752),formation(frames));
    assert(formation(frames).every(p=>Math.abs(p[3])<1e-6),"final bow faces audience");
}
run().catch(error=>{console.error(error);process.exitCode=1;});
