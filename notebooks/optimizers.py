#Optimization algorithms from scratch (Task 6), NumPy only
#The formulas and names (V, S, beta) follow the lecture "Deep Learning-V"
#
#Batch GD, SGD and Mini-batch GD use the same update rule (update_gd).
#They only differ in the batch size: all the headlines, 1 headline, or 64 headlines.
import numpy as np

def initialize_optimizer(parameters):
    #V: moving average of the gradients, S: moving average of the squared gradients
    state={'V':{},'S':{},'t':0}
    for name in parameters:
        state['V'][name]=np.zeros(parameters[name].shape)
        state['S'][name]=np.zeros(parameters[name].shape)
    return state

def update_gd(parameters,grads,lr):
    #W=W-lr*dW
    for name in parameters:
        parameters[name]=parameters[name]-lr*grads['d'+name]
    return parameters

def update_momentum(parameters,grads,lr,state,beta=0.9):
    #V=beta*V+(1-beta)*dW,  W=W-lr*V
    V=state['V']
    for name in parameters:
        V[name]=beta*V[name]+(1-beta)*grads['d'+name]
        parameters[name]=parameters[name]-lr*V[name]
    return parameters

def update_rmsprop(parameters,grads,lr,state,beta=0.9,epsilon=1e-8):
    #S=beta*S+(1-beta)*dW^2,  W=W-lr*dW/(sqrt(S)+epsilon)
    S=state['S']
    for name in parameters:
        S[name]=beta*S[name]+(1-beta)*grads['d'+name]**2
        parameters[name]=parameters[name]-lr*grads['d'+name]/(np.sqrt(S[name])+epsilon)
    return parameters

def update_adam(parameters,grads,lr,state,beta1=0.9,beta2=0.999,epsilon=1e-8,bias_correction=False):
    #V as in Momentum, S as in RMSProp,  W=W-lr*V/(sqrt(S)+epsilon)
    V,S=state['V'],state['S']
    state['t']=state['t']+1
    for name in parameters:
        V[name]=beta1*V[name]+(1-beta1)*grads['d'+name]
        S[name]=beta2*S[name]+(1-beta2)*grads['d'+name]**2
        V_new,S_new=V[name],S[name]
        if bias_correction:
            #not in our lecture: V and S start from 0, so they are too small in the first updates
            V_new=V[name]/(1-beta1**state['t'])
            S_new=S[name]/(1-beta2**state['t'])
        parameters[name]=parameters[name]-lr*V_new/(np.sqrt(S_new)+epsilon)
    return parameters

def update_adam_fast(parameters,grads,lr,state,beta1=0.9,beta2=0.999,epsilon=1e-8):
    #Exactly the same steps and results as update_adam. It writes into the same arrays again and again
    #(out=...) in place of creating new ones, which is faster. Used only for the long searches of Tasks 7 and 8
    V,S=state['V'],state['S']
    if 'space' not in state:
        state['space']={name:(np.empty(parameters[name].shape),np.empty(parameters[name].shape)) for name in parameters}
    for name in parameters:
        a,b=state['space'][name]
        dW=grads['d'+name]
        V[name]*=beta1
        V[name]+=np.multiply(1-beta1,dW,out=a)
        S[name]*=beta2
        S[name]+=np.multiply(1-beta2,np.square(dW,out=a),out=a)
        np.sqrt(S[name],out=a)
        a+=epsilon
        np.multiply(lr,V[name],out=b)
        b/=a
        parameters[name]=parameters[name]-b
    return parameters

def update_parameters(optimizer,parameters,grads,lr,state,beta=0.9):
    if optimizer=='gd':
        parameters=update_gd(parameters,grads,lr)
    if optimizer=='momentum':
        parameters=update_momentum(parameters,grads,lr,state,beta)
    if optimizer=='rmsprop':
        parameters=update_rmsprop(parameters,grads,lr,state)
    if optimizer=='adam':
        parameters=update_adam(parameters,grads,lr,state)
    if optimizer=='adam_fast':
        parameters=update_adam_fast(parameters,grads,lr,state)
    if optimizer=='adam_corrected':
        parameters=update_adam(parameters,grads,lr,state,bias_correction=True)
    return parameters
