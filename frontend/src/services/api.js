import axios from "axios"

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || "/api",
    timeout:120000
})

sessionStorage.removeItem("docmind-access")
const account = JSON.parse(sessionStorage.getItem("docmind-account") || "null")
export const username = account?.username

function guestToken() {
    let token = sessionStorage.getItem("docmind-guest")
    if (!token) {
        const bytes = crypto.getRandomValues(new Uint8Array(32))
        token = Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("")
        sessionStorage.setItem("docmind-guest", token)
    }
    return token
}

api.defaults.headers.common.Authorization = account
    ? `Bearer ${account.token}` : `Guest ${guestToken()}`

function switchWorkspace(next) {
    sessionStorage.removeItem("selectedDocument")
    if (next) sessionStorage.setItem("docmind-account", JSON.stringify(next))
    else sessionStorage.removeItem("docmind-account")
    window.location.reload()
}

api.interceptors.response.use(response => response, error => {
    if (account && error.response?.status === 401) switchWorkspace(null)
    return Promise.reject(error)
})

export async function authenticate(register, username, password) {
    const path = register ? "/auth/register" : "/auth/login"
    const { data } = await api.post(path, { username, password })
    switchWorkspace(data)
}

export async function signOut() {
    try {
        await api.post("/auth/logout")
    } finally {
        switchWorkspace(null)
    }
}

export const getDocuments= async () => {
    const  response =  await api.get("/documents")

    return response.data.documents;
}

export const getMessages = async () => {
    const response = await api.get("/messages")
    return response.data.messages;
}

export const uploadDocument  = async (file) => {
    const formData = new FormData()

    formData.append("file",file)

    const response = await api.post("/upload",formData)

    return  response.data;
}

export const askQuestion = async (question,documentId = null) => {


    const response= await api.post("/ask",{
        question,document_id:documentId
    })

    return response.data;
}

export const checkHealth = async () => {

    const  response = await api.get("/health")

    return  response.data;
}

export default api
