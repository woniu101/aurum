import * as DialogPrimitive from '@radix-ui/react-dialog'
import * as SwitchPrimitive from '@radix-ui/react-switch'
import * as TooltipPrimitive from '@radix-ui/react-tooltip'
import * as SelectPrimitive from '@radix-ui/react-select'
import { Check, ChevronDown, ChevronUp, X } from 'lucide-react'
import { clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'
import type { ReactNode, ButtonHTMLAttributes } from 'react'

export const cn = (...values: Parameters<typeof clsx>) => twMerge(clsx(...values))

export function Select({ value, onChange, label, options, className, placeholder }: { value: string; onChange: (value: string) => void; label: string; options: { value: string; label: string; mark?: string }[]; className?: string; placeholder?: string }) {
  return <SelectPrimitive.Root value={value} onValueChange={onChange}><SelectPrimitive.Trigger className={cn('app-select', className)} aria-label={label}><SelectPrimitive.Value placeholder={placeholder} /><SelectPrimitive.Icon><ChevronDown size={16} /></SelectPrimitive.Icon></SelectPrimitive.Trigger><SelectPrimitive.Portal><SelectPrimitive.Content className="select-menu" position="popper" sideOffset={6} collisionPadding={12}><SelectPrimitive.ScrollUpButton className="select-scroll"><ChevronUp size={16} /></SelectPrimitive.ScrollUpButton><SelectPrimitive.Viewport>{options.map(item => <SelectPrimitive.Item key={item.value} value={item.value} className="select-item">{item.mark && <span className="select-mark">{item.mark}</span>}<SelectPrimitive.ItemText>{item.label}</SelectPrimitive.ItemText><SelectPrimitive.ItemIndicator className="select-check"><Check size={16} /></SelectPrimitive.ItemIndicator></SelectPrimitive.Item>)}</SelectPrimitive.Viewport><SelectPrimitive.ScrollDownButton className="select-scroll"><ChevronDown size={16} /></SelectPrimitive.ScrollDownButton></SelectPrimitive.Content></SelectPrimitive.Portal></SelectPrimitive.Root>
}

export function Button({ className, children, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: string }) {
  const { variant, ...rest } = props
  return <button className={cn('button', variant && `button-${variant}`, className)} {...rest}>{children}</button>
}

export function Hint({ text, children }: { text: string; children: ReactNode }) {
  return <TooltipPrimitive.Root delayDuration={250}><TooltipPrimitive.Trigger asChild>{children}</TooltipPrimitive.Trigger><TooltipPrimitive.Portal><TooltipPrimitive.Content className="tooltip" sideOffset={7}>{text}<TooltipPrimitive.Arrow /></TooltipPrimitive.Content></TooltipPrimitive.Portal></TooltipPrimitive.Root>
}

export function Switch({ checked, onChange, label }: { checked: boolean; onChange: (checked: boolean) => void; label: string }) {
  return <SwitchPrimitive.Root className="switch" checked={checked} onCheckedChange={onChange} aria-label={label}><SwitchPrimitive.Thumb className="switch-thumb" /></SwitchPrimitive.Root>
}

export function Modal({ open, onOpenChange, title, description, children, wide = false, className }: { open: boolean; onOpenChange: (open: boolean) => void; title: string; description: string; children: ReactNode; wide?: boolean; className?: string }) {
  return <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}><DialogPrimitive.Portal><DialogPrimitive.Overlay className="modal-overlay" /><DialogPrimitive.Content className={cn('modal', wide && 'modal-wide', className)}><div className="modal-heading"><div><DialogPrimitive.Title>{title}</DialogPrimitive.Title><DialogPrimitive.Description>{description}</DialogPrimitive.Description></div><DialogPrimitive.Close className="icon-button" aria-label="关闭对话框"><X size={20} /></DialogPrimitive.Close></div><div className="modal-body">{children}</div></DialogPrimitive.Content></DialogPrimitive.Portal></DialogPrimitive.Root>
}
