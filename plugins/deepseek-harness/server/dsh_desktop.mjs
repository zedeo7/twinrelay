import { createServer } from 'node:http'
import { randomBytes, randomUUID, timingSafeEqual } from 'node:crypto'
import { mkdir, readFile, rename, rm, stat, writeFile } from 'node:fs/promises'
import { dirname, isAbsolute, join } from 'node:path'

export const name = 'twinrelay-desktop'
export const inject = ['sessionController', 'workspaceController']
const uuid = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i
const relayRequestPrefix = 'twinrelay-'

export function textContent(content) {
  if (typeof content === 'string') return content
  return (Array.isArray(content) ? content : [])
    .filter(part => part?.type === 'text' && typeof part.text === 'string')
    .map(part => part.text).join('\n')
}

export function completedTurns(records) {
  const turns = []
  let messages = [], active = false, answer = '', requestIds = []
  for (const { event } of records) {
    if (!event) continue
    if (event.type === 'turn/start') {
      if (active) messages = []
      active = true
      answer = ''
      requestIds = []
    } else if (event.type === 'user/message') {
      const text = textContent(event.data?.content)
      const id = event.data?.source?.rpcId
      if (text) messages.push(text)
      if (typeof id === 'string') requestIds.push(id)
    } else if (event.type === 'assistant/message' && active) {
      answer = textContent(event.data?.message?.content) || answer
    } else if (event.type === 'turn/end' && active) {
      const reason = event.data?.reason?.kind ?? 'unknown'
      const at = new Date(event.time).toISOString()
      turns.push({
        key: String(event.seq), requestIds: [...requestIds], reason, at,
        task: messages.join('\n').slice(0, 800), answer: answer.slice(0, 24000),
        source: requestIds.some(id => id.startsWith(relayRequestPrefix)) ? 'relay' : 'native',
      })
      messages = []; requestIds = []; active = false
    }
  }
  return turns
}

async function publish(path, value) {
  const staged = path + '.' + randomUUID()
  await writeFile(staged, JSON.stringify(value), { mode: 0o600, flag: 'wx' })
  await rename(staged, path)
}

async function requestBody(request) {
  const content = []
  let size = 0
  for await (const block of request) {
    size += block.length
    if (size > 100000) throw new Error('Request too large')
    content.push(block)
  }
  return JSON.parse(Buffer.concat(content).toString('utf8'))
}

function reply(response, status, body) {
  const payload = JSON.stringify(body)
  response.writeHead(status, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
  response.end(payload)
}

export function apply(ctx, config = {}) {
  const root = config.dataHome || process.env.TWINRELAY_DATA_HOME || join(process.env.LOCALAPPDATA, 'TwinRelay')
  const pointer = join(root, 'dsh-desktop.json')
  const token = randomBytes(32).toString('base64url')
  const bearer = Buffer.from('Bearer ' + token)
  const inflight = new Set()
  const address = sessionId => ({ kind: 'session', sessionId })
  const readTurns = async sessionId => {
    const page = await ctx.sessionController.events({ address: address(sessionId), maxMessages: 60 }, AbortSignal.timeout(5000))
    return completedTurns(page.records)
  }
  const readRecord = async conversationId => {
    if (typeof conversationId !== 'string' || !uuid.test(conversationId)) throw new Error('Invalid conversation')
    const path = join(root, 'conversations', conversationId.toLowerCase(), 'conversation.json')
    const record = JSON.parse(await readFile(path, 'utf8'))
    if (record.conversationId !== conversationId || !isAbsolute(record.workspace)
        || !(await stat(record.workspace)).isDirectory()) throw new Error('Unknown linked workspace')
    return record
  }
  const server = createServer(async (request, response) => {
    const header = Buffer.from(request.headers.authorization ?? '')
    if (header.length !== bearer.length || !timingSafeEqual(header, bearer)) {
      reply(response, 401, { error: 'Desktop connector authentication required' }); return
    }
    if (request.method !== 'POST' || !['/turns', '/send'].includes(request.url)) {
      reply(response, 404, { error: 'Unknown desktop operation' }); return
    }
    let phase = "read request"
    try {
      const { conversationId, prompt, requestId } = await requestBody(request)
      const record = await readRecord(conversationId)
      const sessionId = 'session-' + record.conversationId
      if (request.url === '/turns') {
        if (record.sessions['deepseek-harness'] !== sessionId) {
          reply(response, 200, { turns: [] }); return
        }
        const turns = (await readTurns(sessionId)).filter(turn => turn.source === 'native'
          && turn.task && ['completed', 'max-tokens'].includes(turn.reason))
        reply(response, 200, { turns: turns.map(({ key, at, task, answer }) => ({ key, at, task, answer })) })
        return
      }
      if (typeof prompt !== 'string' || !prompt.trim() || prompt.length > 24500 || !uuid.test(requestId ?? '')) {
        reply(response, 400, { error: 'Invalid linked prompt' }); return
      }
      if (inflight.has(sessionId)) {
        reply(response, 409, { error: 'The desktop session already has a linked turn running' }); return
      }
      inflight.add(sessionId)
      try {
        phase = "register workspace"
        const { workspace, created: workspaceCreated } = await ctx.workspaceController.create({ path: record.workspace })
        const title = String(record.label || 'TwinRelay linked conversation').slice(0, 80)
        if (workspaceCreated && record.workspace === join(root, 'conversations', record.conversationId, 'workspace')) {
          await ctx.workspaceController.rename({ workspaceId: workspace.workspaceId, title: 'TwinRelay · ' + title.slice(0, 60) })
        }
        const existing = workspace.sessionIds.includes(sessionId)
        if (!existing) {
          phase = "create session"
          const created = await ctx.sessionController.create({ workspaceId: workspace.workspaceId, sessionId })
          if (created.sessionId !== sessionId) throw new Error('DSH returned a different native session ID')
          phase = "name session"
          await ctx.sessionController.rename({ sessionId, title })
          await ctx.workspaceController.pinSession({ sessionId })
        }
        phase = "resolve session"
        const resolved = await ctx.sessionController.resolveAgent(sessionId)
        if (!resolved.agent) throw new Error('Native session is unavailable')
        const rpcId = relayRequestPrefix + requestId
        phase = "set read-only permissions"
        await resolved.agent.runMaintenance(async () => {
          resolved.agent.session.append([
            ['sandbox/mode', { mode: 'read-only' }],
            ['approval/policy', { policy: 'never' }],
          ])
        })
        phase = "submit prompt"
        await ctx.sessionController.prompt({ sessionId, requestId: rpcId, mode: 'queue',
          content: [{ type: 'text', text: prompt }] }, AbortSignal.timeout(5000))
        const deadline = Date.now() + 92000
        while (Date.now() < deadline && !response.destroyed) {
          phase = "read completed turn"
          const done = (await readTurns(sessionId)).find(turn => turn.requestIds.includes(rpcId))
          if (done) {
            const payload = { sessionId, workspaceId: workspace.workspaceId, text: done.answer }
            if (['completed', 'max-tokens'].includes(done.reason)) reply(response, 200, payload)
            else reply(response, 502, { ...payload, error: 'DSH native turn ended: ' + done.reason })
            return
          }
          await new Promise(resolve => setTimeout(resolve, 450))
        }
        if (!response.destroyed) reply(response, 504, { sessionId, workspaceId: workspace.workspaceId,
          error: 'DSH native turn is still running. Check the desktop conversation before retrying.' })
      } finally { inflight.delete(sessionId) }
    } catch (error) {
      if (!response.headersSent && !response.destroyed) {
        const message = error instanceof Error ? error.message.slice(0, 240) : 'DSH desktop connector failed'
        reply(response, 503, { error: phase + ": " + message })
      }
    }
  })
  server.requestTimeout = 10000
  server.headersTimeout = 5000
  let stopped = false
  server.on('error', () => ctx.logger.warn('TwinRelay native connector could not listen on loopback.'))
  server.listen(0, '127.0.0.1', () => {
    void (async () => {
      await mkdir(dirname(pointer), { recursive: true })
      if (!stopped) await publish(pointer, { port: server.address().port, token })
    })().catch(() => ctx.logger.warn('TwinRelay native connector could not publish its local status.'))
  })
  ctx.effect(() => () => {
    stopped = true
    server.close()
    void (async () => {
      const current = JSON.parse(await readFile(pointer, 'utf8'))
      if (current.token === token) await rm(pointer)
    })().catch(() => {})
  })
}
