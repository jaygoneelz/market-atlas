// Starts the built server over stdio, lists its tools and calls each one once.
import { Client } from '@modelcontextprotocol/sdk/client/index.js'
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js'

const server = new URL('../dist/server.mjs', import.meta.url).pathname
const client = new Client({ name: 'smoke', version: '1.0.0' })
await client.connect(new StdioClientTransport({ command: process.execPath, args: [server] }))

const { tools } = await client.listTools()
console.log('tools:', tools.map((t) => t.name).join(', '))

const calls = [
  ['summary', {}],
  ['find_must_win', { place: 'Manchester', without_crm_contact: true }],
  ['find_must_win', { place: 'M', without_crm_contact: true, scope: 'all', limit: 3 }],
  ['search_opportunities', { query: 'school', kind: 'tender', limit: 2 }],
  ['territory', { region: 'North West' }],
  ['rep_priorities', { rep: 'R0001' }],
  ['proposed_actions', { limit: 2 }],
  ['buyer_data_health', { limit: 2 }],
  ['find_must_win', { place: 'Atlantis' }],
]
let failures = 0
for (const [name, args] of calls) {
  const res = await client.callTool({ name, arguments: args })
  const text = res.content[0].text
  if (res.isError && name !== 'find_must_win') failures++
  console.log(`\n## ${name} ${JSON.stringify(args)}${res.isError ? ' [error]' : ''}\n${text.slice(0, 600)}${text.length > 600 ? '\n…' : ''}`)
}
const first = JSON.parse((await client.callTool({ name: 'search_opportunities', arguments: { limit: 1 } })).content[0].text).items[0]
const explained = await client.callTool({ name: 'explain_score', arguments: { opportunity: first.opp_key } })
console.log(`\n## explain_score\n${explained.content[0].text.slice(0, 600)}`)
const acct = await client.callTool({ name: 'account', arguments: { company: first.winner ?? 'ltd' } })
console.log(`\n## account\n${acct.content[0].text.slice(0, 300)}`)
await client.close()
process.exit(failures || explained.isError ? 1 : 0)
