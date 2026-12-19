import axios from "axios";

export const api = axios.create({
  baseURL: "/api/v1",
  withCredentials: true,          // the browser sends the login cookie with every request
});

// ---------- Authentication ----------
// Several loaders ask "who is logged in?" at the same moment (the root loader and the page's loader), so callers that
// arrive together share one request. Anything that changes who is logged in forgets the shared answer first.
let pendingMe = null;
const forgetMe = () => { pendingMe = null; };

export const register = async (username, email, password) => {
  forgetMe();
  const { data } = await api.post("auth/register/", { username, email, password });
  forgetMe();
  return data;
};
export const logIn = async (email, password) => {
  forgetMe();
  const { data } = await api.post("auth/login/", { email, password });
  forgetMe();
  return data;
};
export const logOut = async () => {
  forgetMe();
  try {
    await api.post("auth/logout/");
  } catch (err) {
    console.error(err);
  }
  forgetMe();
};
const fetchMe = async () => {
  try {
    const { data } = await api.get("auth/me/");
    return data;
  } catch (err) {
    if ([401, 403].includes(err.response?.status)) return null;
    throw err;
  }
};
// The current user, or null when there is no valid login cookie
export const getMe = () => {
  if (!pendingMe) {
    pendingMe = fetchMe();
    setTimeout(forgetMe, 1000);                  // only share with callers that arrive right now
  }
  return pendingMe;
};
export const updateAccount = async (changes) => {
  forgetMe();
  const data = (await api.patch("auth/me/", changes)).data;
  forgetMe();
  return data;
};
export const deleteAccount = async () => {
  forgetMe();
  const response = await api.delete("auth/me/");
  forgetMe();
  return response;
};

// ---------- Categories ----------
export const getCategories = async () => (await api.get("categories/")).data;
export const getCategory = async (id) => (await api.get(`categories/${id}/`)).data;
export const createCategory = async (form) => (await api.post("categories/", form)).data;
export const updateCategory = async (id, changes) => (await api.patch(`categories/${id}/`, changes)).data;
export const deleteCategory = async (id) => { await api.delete(`categories/${id}/`); };

// ---------- Words ----------
export const getWords = async (categoryId) => (await api.get(`categories/${categoryId}/words/`)).data;
export const createWord = async (categoryId, word) => (await api.post(`categories/${categoryId}/words/`, word)).data;
export const updateWord = async (id, changes) => (await api.patch(`words/${id}/`, changes)).data;
export const deleteWord = async (id) => { await api.delete(`words/${id}/`); };
export const getWordPhoto = async (id) => (await api.get(`words/${id}/photo/`)).data;

// ---------- HSK pool, online lookup, game ----------
export const searchHSK = async (search) => (await api.get("hsk-words/", { params: { search } })).data;
export const lookupWord = async (q) => (await api.get("lookup/", { params: { q } })).data;
export const getGameWords = async (categoryId) => (await api.get(`categories/${categoryId}/game/`, { params: { count: 6 } })).data;