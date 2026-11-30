import { Fragment, cloneElement, isValidElement, useId } from 'react'
import { Tooltip, TooltipContent, TooltipTrigger } from './components/ui/tooltip.jsx'

// A tooltip whose text is also in the page: the hover is a convenience, the hidden node is what a screen reader and
// the keyboard get (a tooltip alone is gone for touch and for who cannot hover).
export function Hint({ text, side = 'top', children }) {
  const id = useId()
  if (!isValidElement(children) || children.type === Fragment)
    throw new Error('Hint needs one element to describe, not text, a fragment or several children')
  if (!text) return children
  const described = [children.props['aria-describedby'], id].filter(Boolean).join(' ')
  // The child's own data-slot, even none, wins over the trigger's when Radix merges them: a cu-* part keeps its look.
  const child = cloneElement(children, { 'aria-describedby': described, 'data-slot': children.props['data-slot'] })
  return (
    <>
      <Tooltip>
        <TooltipTrigger asChild>{child}</TooltipTrigger>
        <TooltipContent side={side}>{text}</TooltipContent>
      </Tooltip>
      <span id={id} className="sr-only">{text}</span>
    </>
  )
}
