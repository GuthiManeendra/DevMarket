import { useEffect, useRef, useState } from 'react'
import { FaArrowLeft, FaPaperPlane, FaRobot, FaTimes } from 'react-icons/fa'
import api from '../../services/api'
import '../../styles/ai-agent.css'

const WELCOME_MESSAGE = {
  role: 'assistant',
  content: 'Hi! I’m the Repohaus assistant. Ask me about projects or portfolios, or start an inquiry right here.',
}

const EMPTY_LEAD = {
  lead_type: 'project',
  name: '',
  email: '',
  phone: '',
  requirements: '',
  budget: '',
  product: '',
  privacy_consent: false,
  website: '',
}

function SiteAssistantWidget() {
  const [isOpen, setIsOpen] = useState(false)
  const [messages, setMessages] = useState([WELCOME_MESSAGE])
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [showInquiry, setShowInquiry] = useState(false)
  const [lead, setLead] = useState(EMPTY_LEAD)
  const [leadError, setLeadError] = useState('')
  const [leadSent, setLeadSent] = useState(false)
  const [isSubmittingLead, setIsSubmittingLead] = useState(false)
  const transcriptRef = useRef(null)
  const inputRef = useRef(null)
  const launcherRef = useRef(null)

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
        setIsOpen(false)
        launcherRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen])

  const sendMessage = async (text = input) => {
    const content = text.trim()
    if (!content || isSending) return

    const nextMessages = [...messages, { role: 'user', content }]
    setMessages(nextMessages)
    setInput('')
    setIsSending(true)

    try {
      const { data } = await api.post('/assistant/chat/', {
        messages: nextMessages.slice(-12).map(({ role, content: message }) => ({
          role,
          content: message,
        })),
      })
      setMessages([...nextMessages, { role: 'assistant', content: data.reply }])
    } catch (error) {
      const detail = error.response?.data?.detail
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
      await api.post('/assistant/leads/', lead)
      setLeadSent(true)
      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content: 'Thanks! Your inquiry has been sent to the Repohaus team. You can keep asking me questions here.',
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

  return (
    <div className="dm-assistant">
      {isOpen && (
        <section
          aria-label="Repohaus AI assistant"
          aria-modal="false"
          className="dm-assistant__panel"
          role="dialog"
        >
          <header className="dm-assistant__header">
            <div className="dm-assistant__identity">
              <span className="dm-assistant__avatar"><FaRobot aria-hidden="true" /></span>
              <div>
                <strong>Repohaus Assistant</strong>
                <span>Projects, portfolios & inquiries</span>
              </div>
            </div>
            <div className="dm-assistant__header-actions">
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
              <button
                aria-label="Close assistant"
                className="dm-assistant__icon-button"
                onClick={() => setIsOpen(false)}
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
                      Phone (optional)
                      <input autoComplete="tel" maxLength={40} name="phone" onChange={updateLead} type="tel" value={lead.phone} />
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
                    <button className="dm-assistant__submit" disabled={isSubmittingLead} type="submit">
                      {isSubmittingLead ? 'Sending…' : 'Send inquiry'}
                    </button>
                  </form>
                </>
              )}
            </div>
          ) : (
            <>
              <div aria-live="polite" className="dm-assistant__messages" ref={transcriptRef}>
                {messages.map((message, index) => (
                  <div
                    className={`dm-assistant__message dm-assistant__message--${message.role}`}
                    key={`${index}-${message.role}`}
                  >
                    {message.content}
                  </div>
                ))}
                {messages.length === 1 && (
                  <div className="dm-assistant__quick-actions">
                    <button onClick={() => sendMessage('What kinds of software projects are available?')} type="button">
                      Explore projects
                    </button>
                    <button onClick={() => sendMessage('Tell me about your portfolio templates.')} type="button">
                      Portfolio templates
                    </button>
                    <button onClick={startInquiry} type="button">
                      Start an inquiry
                    </button>
                  </div>
                )}
                {isSending && <div className="dm-assistant__typing" role="status">Assistant is typing…</div>}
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
                <button aria-label="Send message" disabled={isSending || !input.trim()} type="submit">
                  <FaPaperPlane aria-hidden="true" />
                </button>
              </form>
              <p className="dm-assistant__notice">
                AI responses may be imperfect. Don’t share passwords or payment details. Chat messages are processed by our AI provider; only inquiries you submit are stored by Repohaus.
              </p>
            </>
          )}
        </section>
      )}

      <button
        aria-expanded={isOpen}
        aria-label={isOpen ? 'Close Repohaus assistant' : 'Open Repohaus assistant'}
        className="dm-assistant__launcher"
        onClick={() => setIsOpen((open) => !open)}
        ref={launcherRef}
        type="button"
      >
        {isOpen ? <FaTimes aria-hidden="true" /> : <FaRobot aria-hidden="true" />}
      </button>
    </div>
  )
}

export default SiteAssistantWidget
