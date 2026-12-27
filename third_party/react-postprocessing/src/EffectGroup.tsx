import { Effect, EffectPass } from 'postprocessing'
import { use, useImperativeHandle, useLayoutEffect, useRef, useState, type ReactNode, type Ref } from 'react'
import type { Group } from 'three'
import { disposePassWithoutEffects, EffectComposerContext, groupPasses } from './EffectComposer'
import { readGroupChildren, updateIfChanged } from './util'

export type EffectGroupProps = {
  /** Toggles the whole pass, like Pass.enabled in vanilla postprocessing - cheap, no reconstruction. */
  enabled?: boolean
  children: ReactNode
  ref?: Ref<EffectPass>
}

// Children go into a hidden group that EffectComposer's walk skips, and the
// combined pass is rendered back at this component's JSX position.
export function EffectGroup({ enabled = true, children, ref }: EffectGroupProps) {
  const { camera, scene, requestRebuild } = use(EffectComposerContext)
  const group = useRef<Group>(null!)
  const effectsRef = useRef<Effect[]>([])
  const [pass, setPass] = useState<EffectPass | null>(null)

  useLayoutEffect(() => {
    const effects = readGroupChildren(group.current, (object): object is Effect => object instanceof Effect)
    if (!updateIfChanged(effectsRef, effects)) return
    if (!effects.length) {
      setPass(null)
      return
    }
    const newPass = new EffectPass(camera, ...effects)
    groupPasses.add(newPass)
    setPass(newPass)
  })

  useLayoutEffect(() => {
    if (!pass) return
    pass.mainCamera = camera
    pass.mainScene = scene
  }, [pass, camera, scene])

  useLayoutEffect(() => {
    if (pass) pass.enabled = enabled
  }, [pass, enabled])

  useLayoutEffect(() => {
    requestRebuild()
  }, [pass, requestRebuild])

  useLayoutEffect(() => {
    return () => {
      if (pass) disposePassWithoutEffects(pass)
    }
  }, [pass])

  useImperativeHandle(ref, () => pass as EffectPass, [pass])

  return (
    <>
      <group ref={group}>{children}</group>
      {pass && <primitive object={pass} />}
    </>
  )
}
