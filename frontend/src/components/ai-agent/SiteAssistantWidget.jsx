import { useCallback, useEffect, useRef, useState } from 'react'
import { FaArrowLeft, FaPaperPlane, FaRedo, FaTimes, FaUser, FaMinus } from 'react-icons/fa'
import useMarketplace from '../../context/useMarketplace'
import api from '../../services/api'
import AssistantMark from './AssistantMark'
import {
  SupportChannelActions,
  SupportHandoffPanel,
  VoiceSupportPanel,
} from './SupportChannels'
import '../../styles/ai-agent.css'

const WELCOME_MESSAGE = {
  role: 'assistant',
  content: "Hi! Welcome to Repohaus. I'm your AI assistant. I can help you explore our services, view our projects, and plan your next project. How can I help you today?",
}

const EMPTY_LEAD = {
  lead_type: 'project',
  name: '',
  email: '',
  phone: '',
  company: '',
  service_required: '',
  project_description: '',
  requirements: '',
  budget: '',
  timeline: '',
  product: '',
  privacy_consent: false,
  website: '',
}

function SiteAssistantWidget() {
  const { authLoading, user } = useMarketplace()
  const [isOpen, setIsOpen] = useState(false)
  const [isMinimized, setIsMinimized] = useState(false)
  const [isClosing, setIsClosing] = useState(false)
  const [messages, setMessages] = useState([WELCOME_MESSAGE])
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [csrfToken, setCsrfToken] = useState('')
  const [csrfReady, setCsrfReady] = useState(false)
  const [serviceStatus, setServiceStatus] = useState('')
  const [whatsappUrl, setWhatsappUrl] = useState('')
  const [conversation, setConversation] = useState(null)
  const [activeSupportPanel, setActiveSupportPanel] = useState('chat')
  const [showInquiry, setShowInquiry] = useState(false)
  const [lead, setLead] = useState(EMPTY_LEAD)
  const [leadError, setLeadError] = useState('')
  const [leadSent, setLeadSent] = useState(false)
  const [isSubmittingLead, setIsSubmittingLead] = useState(false)
  const transcriptRef = useRef(null)
  const inputRef = useRef(null)
  const launcherRef = useRef(null)
  const closeTimerRef = useRef(null)
  const wasLoggedInRef = useRef(false)

  useEffect(() => {
    if (authLoading) return
    if (!user?.isLoggedIn) {
      wasLoggedInRef.current = false
      return
    }

    if (!wasLoggedInRef.current) {
      wasLoggedInRef.current = true
      setIsOpen(true)
      setIsMinimized(false)
    }
  }, [authLoading, user?.isLoggedIn])

  const closeAssistant = useCallback(() => {
    if (isClosing) return
    setIsClosing(true)
    closeTimerRef.current = window.setTimeout(() => {
      setIsOpen(false)
      setIsClosing(false)
    }, 140)
  }, [isClosing])

  useEffect(() => {
    api.get('/support/health/', { withCredentials: true })
      .then(({ data }) => {
        setCsrfToken(data.csrf_token || '')
        setServiceStatus(data.status === 'ready' ? '' : data.message || 'The AI assistant is unavailable.')
        setWhatsappUrl(data.whatsapp_url || '')
      })
      .catch((error) => {
        const data = error.response?.data
        setCsrfToken(data?.csrf_token || '')
        setServiceStatus(data?.message || 'Can’t reach the AI assistant. Check that the website server is running.')
      })
      .finally(() => setCsrfReady(true))
  }, [])

  useEffect(() => {
    if (transcriptRef.current) {
      transcriptRef.current.scrollTop = transcriptRef.current.scrollHeight
    }
  }, [messages, isSending])

  useEffect(() => {
    if (!isOpen) return undefined

    inputRef.current?.focus()
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        closeAssistant()
        launcherRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [closeAssistant, isOpen])

  useEffect(() => () => window.clearTimeout(closeTimerRef.current), [])

  const sendMessage = async (text = input) => {
    const content = text.trim()
    if (!content || isSending || !csrfReady) return

    const nextMessages = [...messages, { role: 'user', content }]
    setMessages(nextMessages)
    setInput('')
    setIsSending(true)

    try {
      const conversationDetails = conversation?.conversation_id
        ? {
          conversation_id: conversation.conversation_id,
          ...(conversation.access_token ? { access_token: conversation.access_token } : {}),
        }
        : {}
      const { data } = await api.post('/support/chat/', {
        message: content,
        ...conversationDetails,
      }, csrfRequestConfig(csrfToken))
      setConversation({
        conversation_id: data.conversation_id,
        access_token: data.access_token || conversation?.access_token || '',
      })
      setMessages([...nextMessages, { role: 'assistant', content: data.reply }])
    } catch (error) {
      const response = error.response?.data
      if (response?.conversation_id) {
        setConversation({
          conversation_id: response.conversation_id,
          access_token: response.access_token || conversation?.access_token || '',
        })
      }
      const detail = response?.detail
      setMessages([
        ...nextMessages,
        {
          role: 'assistant',
          content: detail || 'I couldn’t connect just now. Please try again, or send an inquiry using the button above.',
        },
      ])
    } finally {
      setIsSending(false)
      inputRef.current?.focus()
    }
  }

  const updateLead = (event) => {
    const { name, type, checked, value } = event.target
    setLead((current) => ({
      ...current,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  const submitLead = async (event) => {
    event.preventDefault()
    setLeadError('')
    setIsSubmittingLead(true)
    try {
      const { data } = await api.post('/project-inquiry/', lead, csrfRequestConfig(csrfToken))
      setLeadSent(true)
      setLead(EMPTY_LEAD)
      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content: data.message || 'Thanks! Your inquiry has been sent to the Repohaus team. You can keep asking me questions here.',
        },
      ])
    } catch (error) {
      const validation = error.response?.data
      const message = validation?.detail
        || Object.values(validation || {}).flat().find((value) => typeof value === 'string')
      setLeadError(message || 'We couldn’t send your inquiry. Please check the details and try again.')
    } finally {
      setIsSubmittingLead(false)
    }
  }

  const startInquiry = () => {
    setShowInquiry(true)
    setLeadError('')
    setLeadSent(false)
  }

  const closeInquiry = () => {
    setShowInquiry(false)
    setLeadError('')
  }

  const clearConversation = () => {
    if (isSending) return
    setMessages([WELCOME_MESSAGE])
    setInput('')
    setConversation(null)
    setActiveSupportPanel('chat')
  }

  const restoreOrOpen = () => {
    if (!isOpen) {
      setIsOpen(true)
      setIsMinimized(false)
    } else if (isMinimized) {
      setIsMinimized(false)
    } else {
      closeAssistant()
    }
  }

  return (
    <div className="dm-assistant">
      {isOpen && !isMinimized && (
        <section
          aria-label="Repohaus AI assistant"
          aria-modal="false"
          className={`dm-assistant__panel${isClosing ? ' dm-assistant__panel--closing' : ''}`}
          role="dialog"
        >
          <header className="dm-assistant__header">
            <div className="dm-assistant__identity">
              <span className="dm-assistant__avatar">
                <AssistantMark className="dm-assistant__brand-mark" />
              </span>
              <div>
                <strong>Repohaus Assistant</strong>
                <span>Projects, portfolios & inquiries</span>
              </div>
            </div>
            <div className="dm-assistant__header-actions">
              <button
                aria-label="Clear conversation"
                className="dm-assistant__icon-button"
                disabled={isSending}
                onClick={clearConversation}
                title="Clear conversation"
                type="button"
              >
                <FaRedo aria-hidden="true" />
              </button>
              {showInquiry && (
                <button
                  aria-label="Back to chat"
                  className="dm-assistant__icon-button"
                  onClick={closeInquiry}
                  type="button"
                >
                  <FaArrowLeft aria-hidden="true" />
                </button>
              )}
              {activeSupportPanel !== 'chat' && !showInquiry && (
                <button
                  aria-label="Back to support options"
                  className="dm-assistant__icon-button"
                  onClick={() => setActiveSupportPanel('chat')}
                  type="button"
                >
                  <FaArrowLeft aria-hidden="true" />
                </button>
              )}
              <button
                aria-label="Minimize assistant"
                className="dm-assistant__icon-button"
                onClick={() => setIsMinimized(true)}
                type="button"
              >
                <FaMinus aria-hidden="true" />
              </button>
              <button
                aria-label="Close assistant"
                className="dm-assistant__icon-button"
                onClick={closeAssistant}
                type="button"
              >
                <FaTimes aria-hidden="true" />
              </button>
            </div>
          </header>

          {showInquiry ? (
            <div className="dm-assistant__inquiry">
              {leadSent ? (
                <div className="dm-assistant__success" role="status">
                  <span className="dm-assistant__success-mark">✓</span>
                  <h2>Inquiry sent</h2>
                  <p>Your details have been shared with the Repohaus team. Return to the chat whenever you need help.</p>
                  <button className="dm-assistant__submit" onClick={closeInquiry} type="button">Back to chat</button>
                </div>
              ) : activeSupportPanel === 'handoff' ? (
                <div className="dm-assistant__channel-content">
                  <SupportHandoffPanel
                    conversation={conversation}
                    csrfToken={csrfToken}
                    onBack={() => setActiveSupportPanel('chat')}
                    onConversationChange={setConversation}
                    user={user}
                  />
                </div>
              ) : activeSupportPanel === 'voice' ? (
                <div className="dm-assistant__channel-content">
                  <VoiceSupportPanel
                    conversation={conversation}
                    csrfToken={csrfToken}
                    onBack={() => setActiveSupportPanel('chat')}
                    onConversationChange={setConversation}
                  />
                </div>
              ) : (
                <>
                  <h2>Tell us what you need</h2>
                  <p className="dm-assistant__form-intro">Share a few details so the team can follow up. Fields marked * are required.</p>
                  <form className="dm-assistant__form" onSubmit={submitLead}>
                    <label>
                      What is this about? *
                      <select name="lead_type" onChange={updateLead} required value={lead.lead_type}>
                        <option value="project">Start a project</option>
                        <option value="purchase">Buying a project</option>
                        <option value="portfolio">Portfolio inquiry</option>
                      </select>
                    </label>
                    <label>
                      Requirements *
                      <textarea
                        maxLength={5000}
                        minLength={10}
                        name="requirements"
                        onChange={updateLead}
                        placeholder="What are you looking to build or buy?"
                        required
                        rows={3}
                        value={lead.requirements}
                      />
                    </label>
                    <label>
                      Project description{lead.lead_type === 'project' ? ' *' : ''}
                      <textarea
                        maxLength={2000}
                        minLength={lead.lead_type === 'project' ? 10 : undefined}
                        name="project_description"
                        onChange={updateLead}
                        placeholder="Describe the outcome you want"
                        required={lead.lead_type === 'project'}
                        rows={2}
                        value={lead.project_description}
                      />
                    </label>
                    <label>
                      Service or category you need
                      <input
                        maxLength={180}
                        name="service_required"
                        onChange={updateLead}
                        placeholder="Describe the service or product"
                        required
                        value={lead.service_required}
                      />
                    </label>
                    <label>
                      Approximate budget
                      <input
                        maxLength={120}
                        name="budget"
                        onChange={updateLead}
                        placeholder="e.g. ₹10,000–₹20,000"
                        value={lead.budget}
                      />
                    </label>
                    <label>
                      Product name (if relevant)
                      <input
                        maxLength={220}
                        name="product"
                        onChange={updateLead}
                        placeholder="Project or portfolio name"
                        value={lead.product}
                      />
                    </label>
                    <div className="dm-assistant__form-row">
                      <label>
                        Your name *
                        <input autoComplete="name" maxLength={150} name="name" onChange={updateLead} required value={lead.name} />
                      </label>
                      <label>
                        Email *
                        <input autoComplete="email" name="email" onChange={updateLead} required type="email" value={lead.email} />
                      </label>
                    </div>
                    <label>
                      Company (optional)
                      <input autoComplete="organization" maxLength={180} name="company" onChange={updateLead} value={lead.company} />
                    </label>
                    <label>
                      Phone (optional)
                      <input autoComplete="tel" maxLength={40} name="phone" onChange={updateLead} type="tel" value={lead.phone} />
                    </label>
                    <label>
                      Expected timeline (optional)
                      <input
                        maxLength={120}
                        name="timeline"
                        onChange={updateLead}
                        placeholder="e.g. Start next month"
                        value={lead.timeline}
                      />
                    </label>
                    <label className="dm-assistant__consent">
                      <input checked={lead.privacy_consent} name="privacy_consent" onChange={updateLead} required type="checkbox" />
                      <span>I agree that Repohaus may store these details to respond to my inquiry.</span>
                    </label>
                    <input
                      aria-hidden="true"
                      autoComplete="off"
                      className="dm-assistant__honeypot"
                      name="website"
                      onChange={updateLead}
                      tabIndex={-1}
                      value={lead.website}
                    />
                    {leadError && <p className="dm-assistant__error" role="alert">{leadError}</p>}
                    <button className="dm-assistant__submit"                     disabled={isSubmittingLead || !csrfReady} type="submit">
                      {isSubmittingLead ? 'Sending…' : csrfReady ? 'Send inquiry' : 'Connecting…'}
                    </button>
                  </form>
                </>
              )}
            </div>
          ) : (
            <>
              <div aria-live="polite" className="dm-assistant__messages" ref={transcriptRef}>
                {serviceStatus && (
                  <p className="dm-assistant__service-alert" role="status">
                    {serviceStatus}
                  </p>
                )}
                {messages.map((message, index) => (
                  <div className={`dm-assistant__message-row dm-assistant__message-row--${message.role}`} key={`${index}-${message.role}`}>
                    <span aria-hidden="true" className={`dm-assistant__message-avatar dm-assistant__message-avatar--${message.role}`}>
                      {message.role === 'assistant'
                        ? <AssistantMark className="dm-assistant__brand-mark" />
                        : <FaUser />}
                    </span>
                    <div className={`dm-assistant__message dm-assistant__message--${message.role}`}>
                      {message.content}
                    </div>
                  </div>
                ))}
                {messages.length === 1 && (
                  <>
                    <div className="dm-assistant__quick-actions">
                      <button disabled={!csrfReady || isSending} onClick={() => sendMessage('What services does Repohaus offer?')} type="button">
                        Explore services
                      </button>
                      <button disabled={!csrfReady || isSending} onClick={() => sendMessage('Show me the published projects.')} type="button">
                        View projects
                      </button>
                      <button disabled={!csrfReady || isSending} onClick={() => sendMessage('I want to discuss a project.')} type="button">
                        Discuss a project
                      </button>
                      <button disabled={!csrfReady || isSending} onClick={() => sendMessage('I would like to get a quote.')} type="button">
                        Get a quote
                      </button>
                    </div>
                  </>
                )}
                <SupportChannelActions
                  onHandoff={() => setActiveSupportPanel('handoff')}
                  onVoice={() => setActiveSupportPanel('voice')}
                  whatsappUrl={whatsappUrl}
                />
                {isSending && <div className="dm-assistant__typing" role="status">Assistant is typing…</div>}
                {messages.length > 1 && (
                  <button className="dm-assistant__clear-link" disabled={isSending} onClick={clearConversation} type="button">
                    Clear conversation
                  </button>
                )}
              </div>
              <button className="dm-assistant__inquiry-link" onClick={startInquiry} type="button">
                Start a project or purchase inquiry
              </button>
              <form
                className="dm-assistant__composer"
                onSubmit={(event) => {
                  event.preventDefault()
                  sendMessage()
                }}
              >
                <textarea
                  aria-label="Message the Repohaus assistant"
                  maxLength={2000}
                  onChange={(event) => setInput(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' && !event.shiftKey) {
                      event.preventDefault()
                      sendMessage()
                    }
                  }}
                  placeholder="Ask a question…"
                  ref={inputRef}
                  rows={1}
                  value={input}
                />
                <button aria-label="Send message" disabled={isSending || !csrfReady || !input.trim()} type="submit">
                  <FaPaperPlane aria-hidden="true" />
                </button>
              </form>
              <p className="dm-assistant__notice">
                AI responses may be imperfect. Don’t share passwords or payment details. Chat messages are stored to maintain support context; published business knowledge is retrieved securely by the server.
              </p>
            </>
          )}
        </section>
      )}

      <button
        aria-expanded={isOpen && !isMinimized}
        aria-label={!isOpen ? 'Open Repohaus assistant' : isMinimized ? 'Restore Repohaus assistant' : 'Close Repohaus assistant'}
        className="dm-assistant__launcher"
        onClick={restoreOrOpen}
        ref={launcherRef}
        type="button"
      >
        {isOpen && !isMinimized
          ? <FaTimes aria-hidden="true" />
          : <AssistantMark className="dm-assistant__brand-mark" />}
      </button>
    </div>
  )
}

function csrfRequestConfig(token) {
  return {
    withCredentials: true,
    headers: token ? { 'X-CSRFToken': token } : {},
  }
}

export default SiteAssistantWidget
