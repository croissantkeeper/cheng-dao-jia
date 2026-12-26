// Share of a full melt absorbed per minute at C degrees Celsius. m in kg, a in m2. See docs/method.md
export const LIM=[.15,.4,.7],SIZES=[{m:.30,a:.041},{m:.80,a:.075},{m:.07,a:.013}];
export const state=f=>f<LIM[0]?0:f<LIM[1]?1:f<LIM[2]?2:3;
export const U=9.5,FREEZE=-2.5,HEAT=195000;
export const share=(C,m,a)=>U*a*Math.max(C-FREEZE,0)*60/(m*HEAT);
