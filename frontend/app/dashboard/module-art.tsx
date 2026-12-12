const book = <><path fill="#fff" d="M7 12h20l9 5 9-5h20v36H43l-7 4-7-4H7z" /><path d="M36 17v34M14 22h12m-12 7h14m-14 7h9M44 22h13m-13 7h14m-14 7h9" /></>;
const lens = <><path strokeWidth="6" d="m49 37 14 14" /><circle cx="40" cy="27" r="15" fill="#e2f7ff" fillOpacity=".75" /><path stroke="white" d="M30 26q1-7 8-9" /></>;
const calendar = <><rect x="9" y="10" width="54" height="40" rx="4" fill="white" /><path fill="#ef4558" d="M9 11h54v11H9z" /><path d="M20 6v9M52 6v9M17 30h5m7 0h5m7 0h5m7 0h3M17 39h5m7 0h5m7 0h5" /></>;
const paper = <><rect x="15" y="6" width="40" height="46" rx="2" fill="white" /><path d="M23 18h24M23 26h24M23 34h15M23 42h10" /></>;
const tick = <path stroke="#099767" strokeWidth="5" d="m38 39 7 7 19-22" />;
const cap = <><path fill="#1279b7" d="M19 17v12q17 11 34 0V17z" /><path fill="#143858" d="M4 15 36 4l32 11-32 11z" /><path stroke="#f89e16" d="M36 15 12 21v13" /></>;
const people = <>{[15,57,36].map(x => <g key={x} fill={x === 36 ? "#163853" : "#1499d4"} stroke="white"><circle cx={x} cy={x === 36 ? 16 : 22} r="9" /><path d={`M${x-13} 48v-7a13 13 0 0 1 26 0v7z`} /></g>)}</>;
const art = {
  courses: <><path fill="#ffb629" d="m7 42 30-9 28 9-30 12z" /><path fill="#f04a44" d="m7 35 30-9 28 9-30 12z" />{cap}</>,
  attendance: people,
  profile: <><circle cx="36" cy="28" r="24" fill="#edf7ff" /><circle fill="#298dc8" cx="36" cy="21" r="10" /><path fill="#298dc8" d="M19 44q17-26 34 0-17 16-34 0z" /></>,
  calendar,
  timetable: <>{calendar}<circle cx="53" cy="39" r="14" fill="white" /><path d="M53 30v9l7 4" /></>,
  exams: <>{paper}{tick}<path stroke="#e33c51" strokeWidth="5" d="M12 10h30" /></>,
  assignments: <><rect x="5" y="11" width="62" height="35" rx="3" fill="#eef9ff" /><path d="M36 46v7M23 53h26" /><path stroke="#ef4558" fill="white" d="M19 4h34v35H19zM25 13h22M25 20h22M25 27h16" /></>,
  grades: <g stroke="#7125ab">{book}{lens}</g>,
  fees: <g stroke="#476442">{[20,13,6].map(y => <g key={y} transform={`translate(8 ${y})`}><rect width="55" height="29" rx="3" fill="#b3d99b" /><circle cx="27" cy="14" r="9" fill="#edf8df" /><path d="M6 14h5m32 0h5" /></g>)}<path fill="#ffcc70" stroke="#bb761b" d="M23 6h9v43h-9z" /></g>,
  events: <>{calendar}<circle cx="51" cy="36" r="17" fill="#f44257" stroke="white" /><path fill="white" stroke="none" d="m51 23 4 8 9 1-7 6 2 9-8-5-8 5 2-9-7-6 9-1z" /></>,
  announcements: <><path fill="#185587" d="m19 30 8 22h10l-7-22z" /><path fill="#ffb12d" d="M10 19h18L53 6v38L28 32H10z" /><path d="M28 19v13M60 25h9m-10-9 6-5m-6 23 6 5" /></>,
  help: <><path strokeWidth="5" d="M12 34v-6a24 24 0 0 1 48 0v9q0 13-20 13" /><path fill="#159ad7" d="M8 26h13v17H8zM51 26h13v17H51z" /><circle cx="37" cy="50" r="4" /></>,
  contacts: <>{people}<path stroke="#e77417" strokeWidth="4" d="M10 53h52" /></>,
  library: <>{["#f48318","#0b88b9","#ed485a","#fbb521","#27885c"].map((fill,i) => <rect key={fill} x={7+i*10} y={9+i%2*6} width="9" height={40-i%2*6} fill={fill} />)}{lens}</>,
  results: <>{paper}<path stroke="#117ab9" strokeWidth="6" d="M35 47V36m10 11V29m10 18V21" /></>,
  plo: <>{cap}<path stroke="#d0900a" strokeWidth="4" d="M21 43h30M27 51h18" /></>,
  qec: <>{paper}{lens}</>,
};

export function ModuleArt({ name }: { name: keyof typeof art }) {
  return <svg viewBox="0 0 72 58" aria-hidden="true" fill="none" stroke="#18364d" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round">{art[name]}</svg>;
}
