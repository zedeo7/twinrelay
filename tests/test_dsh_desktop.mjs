import test from 'node:test'
import assert from 'node:assert/strict'
import { completedTurns } from '../plugins/deepseek-harness/server/dsh_desktop.mjs'

const record = (seq, type, data) => ({type:'event',event:{seq,type,data,time:1700000000000+seq}})
const turn = (seq, rpcId) => [
  record(seq,'turn/start',{}),
  record(seq+1,'user/message',{content:[{type:'text',text:'test prompt'}],source:{rpcId}}),
  record(seq+2,'assistant/message',{message:{content:[{type:'text',text:'intermediate'}]}}),
  record(seq+3,'tool/result',{message:{content:[{type:'text',text:'private tool data'}]}}),
  record(seq+4,'assistant/message',{message:{content:[{type:'text',text:'test answer'}]}}),
  record(seq+5,'turn/end',{reason:{kind:'completed'}})
]

test('projects completed native and linked turns without tool output', ()=>{
  const turns=completedTurns([...turn(1,'desktop-1'),...turn(20,'twinrelay-1')])
  assert.deepEqual(turns.map(x=>[x.source,x.task,x.answer]),[
    ['native','test prompt','test answer'],['relay','test prompt','test answer']
  ])
})

test('an unfinished turn is not projected as a final answer',()=>{
  assert.deepEqual(completedTurns(turn(1,'desktop-1').slice(0,-1)),[])
})
