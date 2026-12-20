// The few Node APIs the server uses, declared here instead of adding @types/node.
declare module 'node:fs' {
  export function readFileSync(path: string, encoding: 'utf8'): string
}
declare module 'node:path' {
  export function resolve(...paths: string[]): string
}
declare module 'node:url' {
  export function fileURLToPath(url: URL | string): string
}
declare const process: { env: Record<string, string | undefined> }
