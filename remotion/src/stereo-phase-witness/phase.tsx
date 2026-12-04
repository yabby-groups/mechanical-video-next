import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame} from 'remotion';

const blue = '#4ad9ff';
const amber = '#ffac58';
const white = '#f2f8fd';
const tau = 2 * Math.PI;
const beat = (t: number) => Math.sin(tau * t / 2.4);

const Trace = ({x, y, color, title, time, value}: {
  x: number; y: number; color: string; title: string;
  time: number; value: (t: number) => number;
}) => {
  const width = 320;
  const points = Array.from({length: 81}, (_, i) => {
    const u = i / 80;
    return `${x + u * width},${y - value(time - 3.4 + u * 3.4) * 30}`;
  }).join(' ');
  return <g>
    <text x={x} y={y-44} fill={color} fontSize={22}>{title}</text>
    <path d={`M${x},${y}h${width}`} stroke="#40536a" strokeWidth={2}/>
    <polyline fill="none" stroke={color} strokeWidth={4} points={points}/>
    <circle cx={x+width} cy={y-value(time)*30} r={6} fill={color}/>
  </g>;
};

const Phase = () => {
  const time = useCurrentFrame() / 30;
  const other = (t: number) => t < 10.45 ? beat(t) : -beat(t);
  const l = beat(time), r = other(time);
  const origin = {x: 275, y: 282};
  const mid = {x: origin.x + 70*l, y: origin.y - 70*l};
  const tip = {x: mid.x + 70*r, y: mid.y + 70*r};
  const phaseTitle = time < 10.45 ? '两个声道同相' : '其中一路反相';
  return <AbsoluteFill style={{background:'#101d2a',fontFamily:'PingFang SC, sans-serif'}}>
    <svg viewBox="0 0 960 540" width="100%" height="100%">
      <text x={46} y={70} fill={white} fontSize={33} fontWeight={650}>{phaseTitle}</text>
      <text x={47} y={102} fill="#a7bccd" fontSize={17}>位移分解示意</text>
      <path d="M102,282H446 M275,126V433" stroke="#496077" strokeWidth={2} strokeDasharray="5 8"/>
      <path d="M150,157L275,282L400,157" stroke="#253e51" strokeWidth={17} fill="none" strokeLinecap="round"/>
      <path d={`M${origin.x},${origin.y}L${mid.x},${mid.y}`} stroke={blue} strokeWidth={8} strokeLinecap="round"/>
      <path d={`M${mid.x},${mid.y}L${tip.x},${tip.y}`} stroke={amber} strokeWidth={8} strokeLinecap="round"/>
      <path d={`M${origin.x},${origin.y}L${tip.x},${tip.y}`} stroke={white} strokeWidth={3} strokeDasharray="4 6"/>
      <circle cx={tip.x} cy={tip.y} r={14} fill={white} stroke="#101d2a" strokeWidth={4}/>
      <text x={275} y={478} textAnchor="middle" fill={white} fontSize={22}>白点是针尖合位移</text>
      <Trace x={560} y={154} color={blue} title="左声道" time={time} value={beat}/>
      <Trace x={560} y={269} color={amber} title="右声道" time={time} value={other}/>
      <Trace x={560} y={397} color={white} title={time<10.45?'横向 · 和':'纵向 · 差'} time={time}
        value={(t) => time<10.45 ? (beat(t)+other(t))/2 : (beat(t)-other(t))/2}/>
    </svg>
  </AbsoluteFill>;
};

const Root = () => <Composition id="StereoPhaseWitness" component={Phase}
  width={960} height={540} fps={30} durationInFrames={540}/>;
registerRoot(Root);
