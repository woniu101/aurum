let database: Promise<IDBDatabase> | undefined
function open() {
  return database ??= new Promise((resolve, reject) => {
    const request = indexedDB.open('aurum-web', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('kv')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}
export async function load<T>(key: string): Promise<T | undefined> {
  const db = await open()
  return new Promise((resolve, reject) => {
    const request = db.transaction('kv').objectStore('kv').get(key)
    request.onsuccess = () => resolve(request.result as T | undefined)
    request.onerror = () => reject(request.error)
  })
}
export async function save(key: string, value: unknown) {
  return saveAll({[key]:value})
}
export async function saveAll(entries: Record<string, unknown>) {
  const db = await open()
  return new Promise<void>((resolve, reject) => {
    const tx = db.transaction('kv', 'readwrite')
    for (const [key,value] of Object.entries(entries)) tx.objectStore('kv').put(value,key)
    tx.oncomplete = () => resolve()
    tx.onerror = () => reject(tx.error)
    tx.onabort = () => reject(tx.error)
  })
}
