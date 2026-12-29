const fence = /^\s*(`{3,}|~{3,})\s*([\w.+-]*)\s*$/;
const heading = /^(#{1,4})\s+(.+)$/;
const listItem = /^\s*(?:(\d+)\.\s+|[-*+]\s+)(.+)$/;
const tableRule = /^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/;

const cells = line => line.trim().replace(/^\||\|$/g,'').split('|').map(cell=>cell.trim());

export function parsePocketMarkdown(value) {
  const lines=String(value ?? '').replace(/\r\n?/g,'\n').split('\n');
  const blocks=[];
  for(let i=0;i<lines.length;){
    const line=lines[i];
    if(!line.trim()){i++;continue}
    const opening=line.match(fence);
    if(opening){
      const delimiter=opening[1], code=[];
      i++;
      while(i<lines.length){
        const end=lines[i].match(fence);
        if(end&&!end[2]&&end[1][0]===delimiter[0]&&end[1].length>=delimiter.length){i++;break}
        code.push(lines[i++]);
      }
      blocks.push({type:'code',language:opening[2],text:code.join('\n')});
      continue;
    }
    const title=line.match(heading);
    if(title){blocks.push({type:'heading',level:title[1].length,text:title[2]});i++;continue}
    if(line.includes('|')&&tableRule.test(lines[i+1]??'')){
      const headers=cells(line),rows=[];
      i+=2;
      while(i<lines.length&&lines[i].trim()&&lines[i].includes('|')&&!fence.test(lines[i])){
        rows.push(cells(lines[i++]));
      }
      blocks.push({type:'table',headers,rows});
      continue;
    }
    const first=line.match(listItem);
    if(first){
      const ordered=Boolean(first[1]),items=[];
      while(i<lines.length){
        const next=lines[i].match(listItem);
        if(!next||Boolean(next[1])!==ordered)break;
        items.push(next[2]);i++;
      }
      blocks.push({type:'list',ordered,start:Number(first[1]||1),items});
      continue;
    }
    if(/^>\s?/.test(line)){
      const quote=[];
      while(i<lines.length&&/^>\s?/.test(lines[i]))quote.push(lines[i++].replace(/^>\s?/,''));
      blocks.push({type:'quote',text:quote.join('\n')});
      continue;
    }
    const paragraph=[line];
    i++;
    while(i<lines.length&&lines[i].trim()&&!fence.test(lines[i])&&!heading.test(lines[i])
          &&!listItem.test(lines[i])&&!/^>/.test(lines[i])
          &&!(lines[i].includes('|')&&tableRule.test(lines[i+1]??''))){
      paragraph.push(lines[i++]);
    }
    blocks.push({type:'paragraph',text:paragraph.join('\n')});
  }
  return blocks;
}

function inline(parent,text){
  // The expressions below accept only inline code and bold. HTML and links remain literal text.
  const tokens=/`([^`\n]+)`|\*\*([^*\n]+)\*\*/g;
  let offset=0;
  for(const match of text.matchAll(tokens)){
    parent.append(document.createTextNode(text.slice(offset,match.index)));
    const element=document.createElement(match[1]!==undefined?'code':'strong');
    element.textContent=match[1]??match[2];parent.append(element);
    offset=match.index+match[0].length;
  }
  parent.append(document.createTextNode(text.slice(offset)));
}

async function copyCode(text, code, button){
  try{
    if(!navigator.clipboard?.writeText)throw Error('Clipboard unavailable');
    await navigator.clipboard.writeText(text);
    button.textContent='已复制';
  }catch{
    const range=document.createRange();
    range.selectNodeContents(code);
    const selection=window.getSelection();
    selection.removeAllRanges();selection.addRange(range);
    button.textContent='已选中，请使用系统复制';
  }
}

export function renderPocketMarkdown(parent,value){
  for(const block of parsePocketMarkdown(value)){
    if(block.type==='code'){
      const figure=document.createElement('figure');figure.className='output-code';
      const bar=document.createElement('figcaption');
      const label=document.createElement('span');label.textContent=block.language||'文本';
      const button=document.createElement('button');button.type='button';button.className='output-copy';button.textContent='复制';
      const pre=document.createElement('pre'),code=document.createElement('code');
      code.textContent=block.text;pre.append(code);
      button.addEventListener('click',()=>copyCode(block.text,code,button));
      bar.append(label,button);figure.append(bar,pre);parent.append(figure);
    }else if(block.type==='table'){
      const scroll=document.createElement('div');scroll.className='output-table';scroll.tabIndex=0;scroll.setAttribute('aria-label','可横向滚动的表格');
      const table=document.createElement('table'),head=table.createTHead(),row=head.insertRow();
      for(const name of block.headers){
        const cell=document.createElement('th');cell.scope='col';inline(cell,name);row.append(cell);
      }
      const body=table.createTBody();
      for(const values of block.rows){
        const record=body.insertRow();
        for(let i=0;i<block.headers.length;i++)inline(record.insertCell(),values[i]??'');
      }
      scroll.append(table);parent.append(scroll);
    }else if(block.type==='list'){
      const list=document.createElement(block.ordered?'ol':'ul');
      if(block.ordered&&block.start>1)list.start=block.start;
      for(const item of block.items){const entry=document.createElement('li');inline(entry,item);list.append(entry)}
      parent.append(list);
    }else{
      const tag=block.type==='heading'?'h'+(block.level+2):block.type==='quote'?'blockquote':'p';
      const element=document.createElement(tag);inline(element,block.text);parent.append(element);
    }
  }
}
