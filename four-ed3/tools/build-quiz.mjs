import {readFileSync,writeFileSync} from 'node:fs';
const [input,output]=process.argv.slice(2);if(!input||!output)throw Error('Usage: node four-ed3/tools/build-quiz.mjs frozen-state.json output.html');
const d=JSON.parse(readFileSync(input,'utf8')),n=d.batch===20?5:10;if(d.engine!=='four_v3'||d.edition!==3||d.stage!=='initial'||d.preview_only!==false||d.scoring_enabled!==true||d.question_count!==n||d.questions.length!==n||d.start_question!==(d.batch-1)*10+1||d.end_question!==d.start_question+n-1||d.questions.some((q,i)=>q.n!==d.start_question+i||Object.keys(q).sort().join(',')!=='asset,n'||!/^\.\/flags\/canonical\/[a-f0-9]{12}\.svg$/.test(q.asset)))throw Error('Invalid state');
const template=readFileSync('four-ed3/templates/quiz.html','utf8');writeFileSync(output,template.replace('__OFFICIAL_STATE__',JSON.stringify(d).replace(/</g,'\\u003c')));

