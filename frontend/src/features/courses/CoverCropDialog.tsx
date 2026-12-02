import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react'
import { CourseFieldHelp } from './CourseFieldHelp'
import { coverBounds, coverCropStyle, type CourseCoverCrop } from './courseCover'

type Point = { x: number; y: number }

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value))
}

function gesture(points: Point[]) {
  const [first, second] = points
  if (!second) return { center: first, distance: 0 }
  return {
    center: { x: (first.x + second.x) / 2, y: (first.y + second.y) / 2 },
    distance: Math.hypot(first.x - second.x, first.y - second.y),
  }
}

function moveCrop(crop: CourseCoverCrop, factor: number, from: Point, to: Point, frame: DOMRect): CourseCoverCrop {
  const zoom = clamp(crop.zoom * factor, 1, 4)
  const before = coverBounds(crop)
  const after = coverBounds({ ...crop, zoom })
  const left = before.left + ((from.x - frame.left) * before.width - (to.x - frame.left) * after.width) / frame.width
  const top = before.top + ((from.y - frame.top) * before.height - (to.y - frame.top) * after.height) / frame.height
  return {
    ...crop,
    zoom,
    x: after.overflowX > 0 ? clamp(left / after.overflowX, 0, 1) : 0.5,
    y: after.overflowY > 0 ? clamp(top / after.overflowY, 0, 1) : 0.5,
  }
}

export function CoverCropDialog({ initialCrop, onFinish }: {
  initialCrop: CourseCoverCrop
  onFinish: (crop?: CourseCoverCrop) => void
}) {
  const [crop, setCrop] = useState(initialCrop)
  const dialogRef = useRef<HTMLDialogElement>(null)
  const stageRef = useRef<HTMLDivElement>(null)
  const frameRef = useRef<HTMLDivElement>(null)
  const pointers = useRef(new Map<number, Point>())

  useEffect(() => {
    const dialog = dialogRef.current!
    const stage = stageRef.current!
    const frame = frameRef.current!
    dialog.showModal()
    stage.focus()

    function zoomWheel(event: WheelEvent) {
      event.preventDefault()
      const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? frame.clientHeight : 1
      const factor = Math.exp(-event.deltaY * unit * 0.002)
      const point = { x: event.clientX, y: event.clientY }
      const bounds = frame.getBoundingClientRect()
      setCrop(current => moveCrop(current, factor, point, point, bounds))
    }

    stage.addEventListener('wheel', zoomWheel, { passive: false })
    return () => {
      stage.removeEventListener('wheel', zoomWheel)
      dialog.close()
    }
  }, [])

  function finish(result?: CourseCoverCrop) {
    dialogRef.current?.close()
    onFinish(result)
  }

  function startPointer(event: PointerEvent<HTMLDivElement>) {
    if (event.button !== 0 || pointers.current.size >= 2) return
    event.currentTarget.setPointerCapture(event.pointerId)
    pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY })
  }

  function movePointer(event: PointerEvent<HTMLDivElement>) {
    if (!pointers.current.has(event.pointerId) || !frameRef.current) return
    const before = gesture([...pointers.current.values()])
    pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY })
    const after = gesture([...pointers.current.values()])
    const factor = before.distance > 0 ? after.distance / before.distance : 1
    const bounds = frameRef.current.getBoundingClientRect()
    setCrop(current => moveCrop(current, factor, before.center, after.center, bounds))
  }

  function zoomTo(zoom: number) {
    const bounds = frameRef.current!.getBoundingClientRect()
    const center = { x: bounds.left + bounds.width / 2, y: bounds.top + bounds.height / 2 }
    setCrop(current => moveCrop(current, zoom / current.zoom, center, center, bounds))
  }

  function moveWithKeyboard(event: KeyboardEvent<HTMLDivElement>) {
    const movement: Record<string, Point> = {
      ArrowLeft: { x: -12, y: 0 },
      ArrowRight: { x: 12, y: 0 },
      ArrowUp: { x: 0, y: -12 },
      ArrowDown: { x: 0, y: 12 },
    }
    const offset = movement[event.key]
    if (!offset) return
    event.preventDefault()
    const bounds = frameRef.current!.getBoundingClientRect()
    setCrop(current => moveCrop(current, 1, { x: 0, y: 0 }, offset, bounds))
  }

  return <dialog className="glass-card course-crop-dialog" ref={dialogRef} aria-labelledby="course-crop-title"
    onCancel={event => { event.preventDefault(); finish() }}
    onClick={event => { if (event.target === event.currentTarget) finish() }}>
    <div className="course-cover-editor">
      <div className="course-field-label">
        <h2 id="course-crop-title">Кадрирование обложки</h2>
        <CourseFieldHelp id="course-crop-help" label="Кадрирование обложки">
          Перетащите фото внутри рамки или используйте клавиши со стрелками. Масштаб меняется колесом мыши,
          ползунком или жестом двумя пальцами. Нажмите «Применить», чтобы сохранить кадр.
        </CourseFieldHelp>
      </div>
      <div className="course-crop-stage" ref={stageRef} role="group" tabIndex={0} aria-label="Область кадрирования"
        aria-describedby="course-crop-help" onKeyDown={moveWithKeyboard}
        onPointerDown={startPointer} onPointerMove={movePointer}
        onLostPointerCapture={event => { pointers.current.delete(event.pointerId) }}>
        <div className="course-cover-crop" ref={frameRef}>
          <img src={crop.image.src} alt="" draggable={false} style={coverCropStyle(crop)} />
        </div>
      </div>
      <div className="course-cover-controls">
        <label htmlFor="course-crop-zoom">Масштаб <output htmlFor="course-crop-zoom">{Math.round(crop.zoom * 100)} %</output></label>
        <input id="course-crop-zoom" type="range" min={1} max={4} step={0.01} value={crop.zoom}
          aria-valuetext={`${Math.round(crop.zoom * 100)} %`} onChange={event => zoomTo(event.currentTarget.valueAsNumber)} />
      </div>
      <div className="course-crop-actions">
        <button className="glass-button" type="button" onClick={() => setCrop({ ...crop, zoom: 1, x: 0.5, y: 0.5 })}>Сбросить</button>
        <button className="glass-button" type="button" onClick={() => finish()}>Отмена</button>
        <button className="glass-button" type="button" onClick={() => finish(crop)}>Применить</button>
      </div>
    </div>
  </dialog>
}
