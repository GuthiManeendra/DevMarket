import { useEffect, useRef, useState } from 'react'
import {
  FaMicrophone,
  FaMicrophoneSlash,
  FaPhone,
  FaWhatsapp,
} from 'react-icons/fa'
import api from '../../services/api'

const requestConfig = (csrfToken) => ({
  withCredentials: true,
  headers: csrfToken ? { 'X-CSRFToken': csrfToken } : {},
})

function conversationPayload(conversation) {
  return {
    conversation_id: conversation.conversation_id,
    ...(conversation.access_token ? { access_token: conversation.access_token } : {}),
  }
}

function persistVoiceCallEnd(call, csrfToken, transcript) {
  const payload = {
    ...conversationPayload(call.conversation),
    call_id: call.callId,
    status: call.status || 'completed',
  }
  if (call.transcriptConsent) payload.transcript = transcript
  return api.post(
    '/support/voice/session/end/',
    payload,
    requestConfig(csrfToken),
  )
}

async function getConversation(conversation, onConversationChange, csrfToken) {
  if (conversation?.conversation_id) return conversation
  const { data } = await api.post(
    '/support/conversations/',
    {},
    requestConfig(csrfToken),
  )
  const nextConversation = {
    conversation_id: data.conversation_id,
    access_token: data.access_token || '',
  }
  onConversationChange(nextConversation)
  return nextConversation
}

export function SupportChannelActions({ whatsappUrl, onVoice, onHandoff }) {
  return (
    <div className="dm-assistant__support-options" aria-label="Support channels">
      {whatsappUrl ? (
        <a
          className="dm-assistant__support-option dm-assistant__support-option--whatsapp"
          href={whatsappUrl}
          rel="noopener noreferrer"
          target="_blank"
        >
          <FaWhatsapp aria-hidden="true" />
          <span>WhatsApp chat</span>
        </a>
      ) : (
        <span className="dm-assistant__support-option dm-assistant__support-option--disabled">
          <FaWhatsapp aria-hidden="true" />
          <span>WhatsApp not configured</span>
        </span>
      )}
      <button className="dm-assistant__support-option" onClick={onVoice} type="button">
        <FaMicrophone aria-hidden="true" />
        <span>Talk to AI</span>
      </button>
      <button className="dm-assistant__support-option" onClick={onHandoff} type="button">
        <FaPhone aria-hidden="true" />
        <span>Human support</span>
      </button>
    </div>
  )
}

export function SupportHandoffPanel({
  csrfToken,
  conversation,
  onConversationChange,
  onBack,
  user,
}) {
  const [values, setValues] = useState({
    name: user?.name
      || [user?.first_name, user?.last_name].filter(Boolean).join(' ')
      || user?.username
      || '',
    email: user?.email || '',
    phone: '',
    subject: '',
    details: '',
    consent: false,
  })
  const [error, setError] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [isSubmitted, setIsSubmitted] = useState(false)

  const update = (event) => {
    const { name, value, checked, type } = event.target
    setValues((current) => ({
      ...current,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setIsSending(true)
    try {
      const activeConversation = await getConversation(
        conversation,
        onConversationChange,
        csrfToken,
      )
      const { data } = await api.post(
        '/support/human-handoff/',
        { ...values, ...conversationPayload(activeConversation) },
        requestConfig(csrfToken),
      )
      onConversationChange({
        ...activeConversation,
        conversation_id: data.conversation_id || activeConversation.conversation_id,
        access_token: data.access_token || activeConversation.access_token,
      })
      setIsSubmitted(true)
    } catch (requestError) {
      const responseData = requestError.response?.data
      setError(
        responseData?.detail
        || Object.values(responseData || {}).flat().find((item) => typeof item === 'string')
        || 'Your request could not be sent. Please check the details and try again.',
      )
    } finally {
      setIsSending(false)
    }
  }

  return (
    <section className="dm-assistant__channel-panel" aria-label="Human support request">
      <button className="dm-assistant__back-link" onClick={onBack} type="button">
        Back to chat
      </button>
      {isSubmitted ? (
        <div className="dm-assistant__handoff-success" role="status">
          <h2>Request queued</h2>
          <p>
            Your request is in the Repohaus support queue. The team can review it
            in the support dashboard and reply using the contact details provided.
          </p>
          <button className="dm-assistant__submit" onClick={onBack} type="button">
            Return to chat
          </button>
        </div>
      ) : (
        <>
          <h2>Talk to a person</h2>
          <p className="dm-assistant__form-intro">
            Share a few details to create a support request for the Repohaus team.
          </p>
          <form className="dm-assistant__form" onSubmit={submit}>
            <label>
              Your name *
              <input
                autoComplete="name"
                maxLength={150}
                name="name"
                onChange={update}
                required
                value={values.name}
              />
            </label>
            <label>
              Email *
              <input
                autoComplete="email"
                name="email"
                onChange={update}
                required
                type="email"
                value={values.email}
              />
            </label>
            <label>
              Phone (optional)
              <input
                autoComplete="tel"
                maxLength={40}
                name="phone"
                onChange={update}
                type="tel"
                value={values.phone}
              />
            </label>
            <label>
              Subject *
              <input
                maxLength={180}
                name="subject"
                onChange={update}
                required
                value={values.subject}
              />
            </label>
            <label>
              How can we help? *
              <textarea
                maxLength={3000}
                minLength={10}
                name="details"
                onChange={update}
                required
                rows={4}
                value={values.details}
              />
            </label>
            <label className="dm-assistant__consent">
              <input
                checked={values.consent}
                name="consent"
                onChange={update}
                required
                type="checkbox"
              />
              <span>I agree Repohaus may store these details to respond to my request.</span>
            </label>
            {error && <p className="dm-assistant__error" role="alert">{error}</p>}
            <button className="dm-assistant__submit" disabled={isSending} type="submit">
              {isSending ? 'Sending…' : 'Request human support'}
            </button>
          </form>
        </>
      )}
    </section>
  )
}

export function VoiceSupportPanel({
  csrfToken,
  conversation,
  onConversationChange,
  onBack,
}) {
  const [callStatus, setCallStatus] = useState('idle')
  const [isMuted, setIsMuted] = useState(false)
  const [transcriptConsent, setTranscriptConsent] = useState(false)
  const [transcript, setTranscript] = useState([])
  const [error, setError] = useState('')
  const peerRef = useRef(null)
  const streamRef = useRef(null)
  const channelRef = useRef(null)
  const audioRef = useRef(null)
  const callRef = useRef(null)
  const conversationRef = useRef(conversation)
  const transcriptRef = useRef([])
  const consentRef = useRef(false)
  const csrfTokenRef = useRef(csrfToken)
  const mountedRef = useRef(true)

  useEffect(() => {
    conversationRef.current = conversation
  }, [conversation])

  useEffect(() => {
    consentRef.current = transcriptConsent
  }, [transcriptConsent])

  useEffect(() => {
    csrfTokenRef.current = csrfToken
  }, [csrfToken])

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      const call = callRef.current
      callRef.current = null
      channelRef.current?.close()
      peerRef.current?.close()
      streamRef.current?.getTracks().forEach((track) => track.stop())
      if (call) {
        persistVoiceCallEnd(
          { ...call, status: 'completed' },
          csrfTokenRef.current,
          transcriptRef.current,
        ).catch(() => {
          console.error('Unable to persist the ended voice support call.')
        })
      }
    }
  }, [])

  const addTranscript = (speaker, content) => {
    const text = typeof content === 'string' ? content.trim() : ''
    if (!text) return
    const next = [...transcriptRef.current, { speaker, content: text }].slice(-40)
    transcriptRef.current = next
    setTranscript(next)
  }

  const cleanupMedia = () => {
    channelRef.current?.close()
    peerRef.current?.close()
    streamRef.current?.getTracks().forEach((track) => track.stop())
    if (audioRef.current) audioRef.current.srcObject = null
    channelRef.current = null
    peerRef.current = null
    streamRef.current = null
    if (mountedRef.current) setIsMuted(false)
  }

  const finishCall = async (callResult = 'completed') => {
    const call = callRef.current
    callRef.current = null
    cleanupMedia()
    setCallStatus('idle')
    if (call) {
      call.status = callResult
      try {
        await persistVoiceCallEnd(call, csrfToken, transcriptRef.current)
      } catch {
        if (mountedRef.current) {
          setError('The call ended, but its status could not be saved.')
        }
      }
    }
  }

  const startCall = async () => {
    setError('')
    setTranscript([])
    transcriptRef.current = []
    setCallStatus('connecting')
    let localStream
    try {
      if (!navigator.mediaDevices?.getUserMedia || !window.RTCPeerConnection) {
        throw new Error('Voice calling is not supported by this browser.')
      }
      localStream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = localStream
      if (!mountedRef.current) {
        localStream.getTracks().forEach((track) => track.stop())
        return
      }
      const activeConversation = await getConversation(
        conversationRef.current,
        onConversationChange,
        csrfToken,
      )
      conversationRef.current = activeConversation
      const peer = new RTCPeerConnection()
      peerRef.current = peer
      localStream.getTracks().forEach((track) => peer.addTrack(track, localStream))
      peer.ontrack = (event) => {
        if (audioRef.current) {
          audioRef.current.srcObject = event.streams[0]
          audioRef.current.play().catch(() => {
            setError('Voice audio could not start. Check your browser audio settings.')
          })
        }
      }
      peer.onconnectionstatechange = () => {
        if (peer.connectionState === 'connected') setCallStatus('connected')
        if (peer.connectionState === 'failed') {
          setError('The voice connection failed. Please try chat or WhatsApp.')
          finishCall('failed')
        }
      }
      const channel = peer.createDataChannel('oai-events')
      channelRef.current = channel
      channel.onmessage = (event) => {
        let payload
        try {
          payload = JSON.parse(event.data)
        } catch {
          return
        }
        if (
          payload.type === 'conversation.item.input_audio_transcription.completed'
          || payload.type === 'response.output_audio_transcript.done'
        ) {
          addTranscript(
            payload.type === 'conversation.item.input_audio_transcription.completed'
              ? 'customer'
              : 'assistant',
            payload.transcript || payload.text,
          )
        }
      }
      const offer = await peer.createOffer()
      await peer.setLocalDescription(offer)
      await waitForIceGathering(peer)
      const { data } = await api.post(
        '/support/voice/session/',
        {
          sdp: peer.localDescription.sdp,
          ...conversationPayload(activeConversation),
          transcript_consent: consentRef.current,
        },
        requestConfig(csrfToken),
      )
      const nextConversation = {
        conversation_id: data.conversation_id || activeConversation.conversation_id,
        access_token: data.access_token || activeConversation.access_token,
      }
      conversationRef.current = nextConversation
      onConversationChange(nextConversation)
      callRef.current = {
        conversation: nextConversation,
        callId: data.call_id,
        transcriptConsent: consentRef.current,
      }
      if (!mountedRef.current) {
        const endedCall = callRef.current
        callRef.current = null
        await persistVoiceCallEnd(
          { ...endedCall, status: 'completed' },
          csrfTokenRef.current,
          transcriptRef.current,
        )
        return
      }
      await peer.setRemoteDescription({ type: 'answer', sdp: data.sdp })
      setCallStatus('connected')
    } catch (requestError) {
      if (!mountedRef.current) {
        if (callRef.current) {
          const endedCall = callRef.current
          callRef.current = null
          persistVoiceCallEnd(
            { ...endedCall, status: 'failed' },
            csrfTokenRef.current,
            transcriptRef.current,
          ).catch(() => {
            console.error('Unable to persist the failed voice support call.')
          })
        }
        return
      }
      const detail = requestError.response?.data?.detail
      setError(
        detail
        || (requestError.name === 'NotAllowedError'
          ? 'Microphone permission was denied. Allow microphone access and try again.'
          : requestError.message || 'Voice support could not connect.'),
      )
      if (callRef.current) {
        await finishCall('failed')
      } else {
        cleanupMedia()
        setCallStatus('idle')
      }
    }
  }

  const toggleMute = () => {
    const track = streamRef.current?.getAudioTracks()[0]
    if (!track) return
    track.enabled = !track.enabled
    setIsMuted(!track.enabled)
  }

  const goBack = async () => {
    if (callRef.current) await finishCall('completed')
    else cleanupMedia()
    onBack()
  }

  return (
    <section className="dm-assistant__channel-panel dm-assistant__voice-panel" aria-label="AI voice assistant">
      <button className="dm-assistant__back-link" onClick={goBack} type="button">
        Back to chat
      </button>
      <h2>Talk to the AI assistant</h2>
      <p className="dm-assistant__form-intro">
        Your live audio is sent to OpenAI to generate replies. Repohaus does not
        record audio. The live transcript is saved only if you opt in below.
      </p>
      <label className="dm-assistant__consent dm-assistant__transcript-consent">
        <input
          checked={transcriptConsent}
          disabled={callStatus !== 'idle'}
          onChange={(event) => setTranscriptConsent(event.target.checked)}
          type="checkbox"
        />
        <span>Allow Repohaus to save this call's text transcript for support follow-up (optional).</span>
      </label>
      <div className="dm-assistant__voice-status" role="status">
        {callStatus === 'connecting' && 'Requesting microphone and connecting…'}
        {callStatus === 'connected' && 'Connected. Speak naturally; you can interrupt the assistant.'}
        {callStatus === 'idle' && 'Your microphone is only used after you start a call.'}
      </div>
      <div className="dm-assistant__voice-controls">
        {callStatus === 'idle' ? (
          <button className="dm-assistant__submit" disabled={!csrfToken} onClick={startCall} type="button">
            <FaMicrophone aria-hidden="true" /> Start voice call
          </button>
        ) : (
          <>
            <button
              aria-label={isMuted ? 'Unmute microphone' : 'Mute microphone'}
              className="dm-assistant__voice-control"
              disabled={callStatus === 'connecting'}
              onClick={toggleMute}
              type="button"
            >
              {isMuted ? <FaMicrophoneSlash aria-hidden="true" /> : <FaMicrophone aria-hidden="true" />}
              {isMuted ? 'Unmute' : 'Mute'}
            </button>
            <button className="dm-assistant__voice-end" onClick={() => finishCall('completed')} type="button">
              <FaPhone aria-hidden="true" /> End call
            </button>
          </>
        )}
      </div>
      {error && <p className="dm-assistant__error" role="alert">{error}</p>}
      {transcript.length > 0 && (
        <div className="dm-assistant__voice-transcript" aria-live="polite">
          <strong>Live transcript</strong>
          {transcript.map((entry, index) => (
            <p key={`${entry.speaker}-${index}`}>
              <b>{entry.speaker === 'customer' ? 'You' : 'Assistant'}:</b> {entry.content}
            </p>
          ))}
        </div>
      )}
      <audio autoPlay className="dm-assistant__audio-output" ref={audioRef} />
    </section>
  )
}

function waitForIceGathering(peer, timeoutMs = 10000) {
  if (peer.iceGatheringState === 'complete') return Promise.resolve()
  return new Promise((resolve) => {
    const finish = () => {
      peer.removeEventListener('icegatheringstatechange', checkState)
      window.clearTimeout(timeout)
      resolve()
    }
    const checkState = () => {
      if (peer.iceGatheringState === 'complete') finish()
    }
    const timeout = window.setTimeout(finish, timeoutMs)
    peer.addEventListener('icegatheringstatechange', checkState)
  })
}
