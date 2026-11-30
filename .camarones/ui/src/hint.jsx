import { cloneElement, useId } from 'react'
import { Tooltip, TooltipContent, TooltipTrigger } from './components/ui/tooltip.jsx'

// A tooltip whose text is also in the page: the hover is a convenience, the hidden node is what a screen reader and
// the keyboard get (a tooltip alone is gone for touch and for who cannot hover).
export function Hint({ text, side = 'top', children }) {
  const id = useId()
  if (!text) return children
  const described = [children.props['aria-describedby'], id].filter(Boolean).join(' ')
  return (
    <>
      <Tooltip>
        <TooltipTrigger asChild>{cloneElement(children, { 'aria-describedby': described })}</TooltipTrigger>
        <TooltipContent side={side}>{text}</TooltipContent>
      </Tooltip>
      <span id={id} className="sr-only">{text}</span>
    </>
  )
}
