import { Fragment, cloneElement, isValidElement, useId } from 'react'
import { Tooltip as TooltipPrimitive } from 'radix-ui'
import { Tooltip, TooltipContent } from './components/ui/tooltip.jsx'

// A tooltip whose text is also in the page: the hover is a convenience, the hidden node is what a screen reader and
// the keyboard get (a tooltip alone is gone for touch and for who cannot hover).
export function Hint({ text, side = 'top', children }) {
  const id = useId()
  if (!isValidElement(children) || children.type === Fragment)
    throw new Error('Hint needs one element to describe, not text, a fragment or several children')
  if (!text) return children
  const described = [children.props['aria-describedby'], id].filter(Boolean).join(' ')
  // Radix's own trigger: shadcn's hands its data-slot to the child, and the scoped reset would strip a cu-* part.
  const child = cloneElement(children, { 'aria-describedby': described })
  return (
    <>
      <Tooltip>
        <TooltipPrimitive.Trigger asChild>{child}</TooltipPrimitive.Trigger>
        <TooltipContent side={side}>{text}</TooltipContent>
      </Tooltip>
      <span id={id} className="sr-only">{text}</span>
    </>
  )
}
