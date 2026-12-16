// Apart from the component, so that fast refresh keeps working.
export const GUIDE_EVENT = 'rc-guide'
export const openGuide = () => window.dispatchEvent(new Event(GUIDE_EVENT))
