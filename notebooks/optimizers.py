#Optimizers from scratch (NumPy only)
#UCS551 mini project, Task 6
#
#An optimizer is the rule that changes the weights after the gradients are known.
#Every function takes the same inputs, so the training loop does not change:
#   parameters : weights and biases (W1,B1,W2,B2,...)
#   grads      : gradients from backward propagation (dW1,dB1,...)
#   lr         : learning rate (size of the step)
#   memory     : what the optimizer remembers from earlier updates (starts as {})
#
#Batch GD, SGD and Mini-batch GD use the same rule, gradient_descent.
#They differ only in the batch size: all rows, 1 row, or 64 rows.
import numpy as np

def gradient_descent(parameters,grads,lr,memory):
    for name in parameters:
        parameters[name]=parameters[name]-lr*grads['d'+name]
    return parameters

def momentum(parameters,grads,lr,memory,beta=0.9):
    #V is the running direction: 0.9 of the old direction + the new gradient
    for name in parameters:
        if 'V_'+name not in memory:
            memory['V_'+name]=np.zeros(parameters[name].shape)
        memory['V_'+name]=beta*memory['V_'+name]+grads['d'+name]
        parameters[name]=parameters[name]-lr*memory['V_'+name]
    return parameters

def rmsprop(parameters,grads,lr,memory,beta=0.9,eps=1e-8):
    #S is the running average of the squared gradient
    #weights with large gradients take smaller steps, and the others take larger steps
    for name in parameters:
        if 'S_'+name not in memory:
            memory['S_'+name]=np.zeros(parameters[name].shape)
        memory['S_'+name]=beta*memory['S_'+name]+(1-beta)*grads['d'+name]**2
        parameters[name]=parameters[name]-lr*grads['d'+name]/(np.sqrt(memory['S_'+name])+eps)
    return parameters

def adam(parameters,grads,lr,memory,beta1=0.9,beta2=0.999,eps=1e-8):
    #Momentum (V) and RMSProp (S) together
    if 't' not in memory:
        memory['t']=0
    memory['t']=memory['t']+1      #number of this update
    t=memory['t']
    for name in parameters:
        if 'V_'+name not in memory:
            memory['V_'+name]=np.zeros(parameters[name].shape)
            memory['S_'+name]=np.zeros(parameters[name].shape)
        memory['V_'+name]=beta1*memory['V_'+name]+(1-beta1)*grads['d'+name]
        memory['S_'+name]=beta2*memory['S_'+name]+(1-beta2)*grads['d'+name]**2
        #bias correction: V and S start from 0, so they are too small in the first updates
        V_correct=memory['V_'+name]/(1-beta1**t)
        S_correct=memory['S_'+name]/(1-beta2**t)
        parameters[name]=parameters[name]-lr*V_correct/(np.sqrt(S_correct)+eps)
    return parameters
