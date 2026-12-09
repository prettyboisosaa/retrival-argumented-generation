export interface Source {
  document: string
  distance: number
}

export interface Message {
  role: 'user' | 'assistant'
  content: string
  sources?: Source[]
}
