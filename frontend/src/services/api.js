import axios from "axios"

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || "/api",
    timeout:120000
})

api.interceptors.request.use((config) => {
    const key = sessionStorage.getItem("docmind-access")
    if (key) config.headers.Authorization = `Bearer ${key}`
    return config
})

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
