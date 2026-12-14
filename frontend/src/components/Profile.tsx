import { FormEvent, useEffect, useRef, useState } from 'react'
import { ImagePlus, Loader2, LogOut, Trash2 } from '../lib/icons'
import { api, friendly } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { User } from '../lib/types'
import { Avatar, ErrorBox, Field, Modal } from '../lib/ui'

const SIZE = 160

function shrink(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    if (!/^image\/(png|jpeg|webp|gif)$/.test(file.type)) {
      reject(new Error('Choose a PNG, JPEG or WebP picture.'))
      return
    }
    if (file.size > 8 * 1024 * 1024) {
      reject(new Error('That picture is too large. Choose one under 8 MB.'))
      return
    }
<<<<<<< HEAD
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => {
      URL.revokeObjectURL(url)
      const side = Math.min(img.width, img.height)
      const canvas = document.createElement('canvas')
      canvas.width = canvas.height = SIZE
      const ctx = canvas.getContext('2d')
      if (!ctx) {
        reject(new Error('This window cannot process pictures.'))
        return
      }
      ctx.drawImage(img, (img.width - side) / 2, (img.height - side) / 2, side, side, 0, 0, SIZE, SIZE)
      resolve(canvas.toDataURL('image/jpeg', 0.86))
    }
    img.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error('That file could not be read as a picture.'))
    }
    img.src = url
=======
    const reader = new FileReader()
    reader.onerror = () => reject(new Error('That file could not be read as a picture.'))
    reader.onload = () => {
      const img = new Image()
      img.onload = () => {
        const side = Math.min(img.width, img.height)
        const canvas = document.createElement('canvas')
        canvas.width = canvas.height = SIZE
        const ctx = canvas.getContext('2d')
        if (!ctx || !side) {
          reject(new Error('That file could not be read as a picture.'))
          return
        }
        ctx.fillStyle = '#ffffff'
        ctx.fillRect(0, 0, SIZE, SIZE)
        ctx.drawImage(img, (img.width - side) / 2, (img.height - side) / 2, side, side, 0, 0, SIZE, SIZE)
        resolve(canvas.toDataURL('image/jpeg', 0.86))
      }
      img.onerror = () => reject(new Error('That file could not be read as a picture.'))
      img.src = String(reader.result)
    }
    reader.readAsDataURL(file)
>>>>>>> 1754911 (Nexus Connect v0.1.4)
  })
}

export default function ProfileModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { user, setUser, logout } = useAuth()
  const [name, setName] = useState('')
  const [busy, setBusy] = useState<'save' | 'picture' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const file = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (open) {
      setName(user?.displayName ?? '')
      setError(null)
      setDone(null)
    }
  }, [open, user?.displayName])

  const patch = async (body: Record<string, unknown>, kind: 'save' | 'picture', message: string) => {
    setBusy(kind)
    setError(null)
    setDone(null)
    try {
      setUser(await api.patch<User>('/api/auth/me', body))
      setDone(message)
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(null)
    }
  }

  const pick = async (f?: File) => {
    if (!f) return
    try {
      await patch({ avatar: await shrink(f) }, 'picture', 'Picture updated.')
    } catch (err) {
      setError(friendly(err))
    }
    if (file.current) file.current.value = ''
  }

  const save = (e: FormEvent) => {
    e.preventDefault()
    void patch({ displayName: name.trim() || null }, 'save', 'Name saved.')
  }

  return (
    <Modal open={open} onClose={onClose} title="Your profile">
      <div className="space-y-4">
        <div className="flex items-center gap-4">
          <Avatar user={user} size={72} />
          <div className="flex min-w-0 flex-wrap gap-2">
            <input ref={file} type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" id="avatar-file" onChange={(e) => void pick(e.target.files?.[0])} />
            <button type="button" className="btn" disabled={busy !== null} onClick={() => file.current?.click()}>
              {busy === 'picture' ? <Loader2 size={15} className="animate-spin" /> : <ImagePlus size={15} />} {user?.avatar ? 'Change picture' : 'Add picture'}
            </button>
            {user?.avatar && (
              <button type="button" className="btn" disabled={busy !== null} onClick={() => void patch({ avatar: null }, 'picture', 'Picture removed.')}>
                <Trash2 size={15} /> Remove
              </button>
            )}
          </div>
        </div>

        {error && <ErrorBox message={error} />}
        {done && !error && (
          <p className="text-sm text-signal" role="status">
            {done}
          </p>
        )}

        <form onSubmit={save} className="space-y-3">
          <Field id="pn" label="Display name" hint="Shown instead of your username. Leave empty to use your username.">
            <input id="pn" className="input" value={name} maxLength={40} placeholder="e.g. Alex" onChange={(e) => setName(e.target.value)} />
          </Field>
          <button className="btn-primary" disabled={busy !== null}>
            {busy === 'save' && <Loader2 size={15} className="animate-spin" />} Save name
          </button>
        </form>

        <dl className="grid gap-2 border-t border-edge/15 pt-3 text-sm">
          <div className="min-w-0"><dt className="muted">Username</dt><dd className="break-words">{user?.username}</dd></div>
          <div className="min-w-0"><dt className="muted">Email</dt><dd className="break-all">{user?.email ?? 'None'}</dd></div>
          <div className="min-w-0"><dt className="muted">Role</dt><dd>{user?.role}</dd></div>
        </dl>

        <button className="btn w-full" onClick={() => void logout()}>
          <LogOut size={15} /> Sign out
        </button>
      </div>
    </Modal>
  )
}
