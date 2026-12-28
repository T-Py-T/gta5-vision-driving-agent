import contextlib
import os

# Keras prints backend banners to stderr on import; silence them, and close the
# devnull handle afterwards.
with open(os.devnull, "w") as devnull, contextlib.redirect_stderr(devnull):
    import keras
    from keras.applications.xception import Xception
    from keras.layers import Dense, GlobalAveragePooling2D
    from keras.models import Model


def get_model(session):

    # create the base pre-trained model
    base_model = Xception(weights=None, include_top=False, input_shape=(270, 480, 3))

    # add a global spatial average pooling layer
    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    # add a fully-connected layer
    x = Dense(1024, activation='relu')(x)
    # putput layer
    predictions = Dense(session.training_dataset_info['number_of_labels'], activation='softmax')(x)
    # model
    model = Model(inputs=base_model.input, outputs=predictions)

    learning_rate = 0.001
    opt = keras.optimizers.adam(lr=learning_rate, decay=1e-5)

    model.compile(loss='categorical_crossentropy',
                  optimizer=opt,
                  metrics=['accuracy'])

    return model
