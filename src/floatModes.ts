export const modes = [
  { id: 'micro', label: '极简' }, { id: 'price', label: '简洁' }, { id: 'dual', label: '双价' },
  { id: 'chart', label: '走势' }, { id: 'capsule', label: '胶囊' }
] as const
export type FloatMode = typeof modes[number]['id']
