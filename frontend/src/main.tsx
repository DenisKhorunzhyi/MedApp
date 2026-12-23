import React from 'react';import ReactDOM from 'react-dom/client';import {RouterProvider} from 'react-router-dom';import {QueryClient,QueryClientProvider} from '@tanstack/react-query';import {AuthProvider} from './app/AuthContext';import {router} from './app/router';import './styles.css'
const client=new QueryClient({defaultOptions:{queries:{staleTime:20_000,retry:1}}})
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><QueryClientProvider client={client}><AuthProvider><RouterProvider router={router}/></AuthProvider></QueryClientProvider></React.StrictMode>)
